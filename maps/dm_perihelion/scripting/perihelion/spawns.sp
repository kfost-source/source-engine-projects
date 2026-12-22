/* Spawn points: loading, per-respawn scoring, reservation.
 *
 * Every respawn re-scores all active points. Distance and history terms are plain arithmetic; line of sight
 * is only traced for the best few candidates, under a per-tick budget, and cached for a moment. */
#define SP_MAX 256
#define SP_CAND 10
#define PT_MAX 96
#define SP_DEATHS 48
enum { AREA_CORE, AREA_RING, AREA_START };

int   g_SpN, g_SpArea[SP_MAX], g_SpTeam[SP_MAX];
float g_SpPos[SP_MAX][3], g_SpYaw[SP_MAX], g_SpReserved[SP_MAX];
int g_PatN, g_PatArea[PT_MAX]; float g_PatPos[PT_MAX][3], g_PatVisited[PT_MAX];      // where bots go when nothing else calls them
float g_SpSeenAt[SP_MAX][4]; int g_SpSeen[SP_MAX][4];               // cached sight result per viewing team: 0 none, 1 line of sight, 2 in view
float g_DeadPos[SP_DEATHS][3], g_DeadAt[SP_DEATHS]; int g_DeadTeam[SP_DEATHS], g_DeadHead;
int   g_SpTraceTick, g_SpTraces, g_SpStartNext[4];
int   g_SpPicks, g_SpInView, g_SpFallback;
float g_SpU[SP_MAX], g_AxisO[2], g_AxisD[2], g_SideAt, g_DeepSince; int g_SideOf[4], g_Flips; bool g_Home[MAXPLAYERS + 1];     // which half each team spawns towards
ConVar cvSpTraces;

/* The axis runs from one team's starting area to the other's. Each team is steered to spawn on the half it holds. When enough
 * enemies have pushed deep into that half and stay there, both teams swap halves; the longer a half is held, the smaller the push needed. */
float Spawns_U(const float p[3]) { float u = (p[0] - g_AxisO[0]) * g_AxisD[0] + (p[1] - g_AxisO[1]) * g_AxisD[1]; return u < -1.0 ? -1.0 : u > 1.0 ? 1.0 : u; }
void Sides_Reset()
{
    float m[4][2]; int n[4];
    for (int i = 0; i < g_SpN; i++) if (g_SpArea[i] == AREA_START && g_SpTeam[i] > 1) { int t = g_SpTeam[i]; m[t][0] += g_SpPos[i][0]; m[t][1] += g_SpPos[i][1]; n[t]++; }
    g_AxisD[0] = g_AxisD[1] = 0.0; g_SideOf[2] = -1; g_SideOf[3] = 1; g_SideAt = GetGameTime(); g_DeepSince = 0.0;
    for (int c = 1; c <= MaxClients; c++) g_Home[c] = false;
    if (n[2] && n[3]) {
        float a[2], l; for (int k = 0; k < 2; k++) { m[2][k] /= float(n[2]); m[3][k] /= float(n[3]); g_AxisO[k] = (m[2][k] + m[3][k]) * 0.5; a[k] = (m[3][k] - m[2][k]) * 0.5; l += a[k] * a[k]; }
        if (l > 1.0) for (int k = 0; k < 2; k++) g_AxisD[k] = a[k] / l;
    }
    for (int i = 0; i < g_SpN; i++) g_SpU[i] = Spawns_U(g_SpPos[i]);
}
void Sides_Think(float now)                                           // once per second
{
    int deep[4], all[4];
    for (int c = 1; c <= MaxClients; c++) {
        if (!IsClientInGame(c) || !IsPlayerAlive(c) || GetClientTeam(c) < 2) continue;
        float p[3]; GetClientAbsOrigin(c, p); int t = GetClientTeam(c); all[t]++;
        float u = Spawns_U(p) * float(g_SideOf[t]);
        if (u > 0.05) g_Home[c] = true; else if (u < -0.30 && g_Home[c]) deep[t]++;                 // only those who came across since the last swap
    }
    float held = now - g_SideAt, need = held < 15.0 ? 2.0 : held < 32.0 ? 0.34 : held < 48.0 ? 0.25 : 0.12; bool push;
    for (int t = 2; t < 4; t++) if (deep[t] > 0 && float(deep[t]) >= need * float(all[t])) push = true;
    if (!push) { g_DeepSince = 0.0; return; }
    if (g_DeepSince <= 0.0) g_DeepSince = now;
    if (now - g_DeepSince < 1.9) return;
    g_SideOf[2] = -g_SideOf[2]; g_SideOf[3] = -g_SideOf[3]; g_SideAt = now; g_DeepSince = 0.0; g_Flips++; for (int c = 1; c <= MaxClients; c++) g_Home[c] = false;
    Stats_Line("X,%d,%d,%d,%.1f", g_SideOf[2], deep[2], deep[3], held);
}
void Spawns_Init() { cvSpTraces = CreateConVar("ph_spawn_traces", "160", "Line of sight traces the spawn picker may use per tick.", 0, true, 16.0); }

void Spawns_Add(const float p[3], float yaw, int area, int team)
{
    if (g_SpN >= SP_MAX) return;
    g_SpPos[g_SpN] = p; g_SpYaw[g_SpN] = yaw; g_SpArea[g_SpN] = area; g_SpTeam[g_SpN] = team; g_SpReserved[g_SpN] = 0.0;
    for (int t = 0; t < 4; t++) g_SpSeenAt[g_SpN][t] = -1.0;
    g_SpN++;
}
void Spawns_Remove(int i)
{
    g_SpN--;
    g_SpPos[i] = g_SpPos[g_SpN]; g_SpYaw[i] = g_SpYaw[g_SpN]; g_SpArea[i] = g_SpArea[g_SpN]; g_SpTeam[i] = g_SpTeam[g_SpN]; g_SpReserved[i] = 0.0;
}
/* No config for this map: use its own spawn entities, so any stock map works at once. */
void Spawns_FromMap()
{
    static const char C[][] = {"info_player_terrorist", "info_player_counterterrorist"};
    for (int k = 0; k < 2; k++) {
        int e = -1;
        while ((e = FindEntityByClassname(e, C[k])) != -1) {
            float p[3], a[3]; GetEntPropVector(e, Prop_Data, "m_vecOrigin", p); GetEntPropVector(e, Prop_Data, "m_angRotation", a);
            Spawns_Add(p, a[1], AREA_START, k + 2); Spawns_Add(p, a[1], AREA_CORE, 0);
        }
    }
}
void Spawns_Death(int v)
{
    int i = g_DeadHead++ % SP_DEATHS;
    GetClientAbsOrigin(v, g_DeadPos[i]); g_DeadAt[i] = GetGameTime(); g_DeadTeam[i] = GetClientTeam(v);
}
bool Spawns_Active(int i) { return g_SpArea[i] == AREA_CORE || (g_SpArea[i] == AREA_RING && g_Large); }

bool Spawns_Free(const float p[3], int self)                         // room for a standing player?
{
    float lo[3] = {-17.0, -17.0, 1.0}, hi[3] = {17.0, 17.0, 73.0};
    TR_TraceHullFilter(p, p, lo, hi, MASK_PLAYERSOLID, Tr_NotSelf, self);
    return !TR_DidHit();
}
public bool Tr_NotSelf(int ent, int mask, any self) { return ent != self; }
public bool Tr_World(int ent, int mask) { return ent == 0 || ent > MaxClients; }

/* Can the enemies of `team` see point i?  0 no, 1 clear line, 2 clear line and it is in front of them. */
int Spawns_Sight(int i, int team, bool force = false)
{
    float now = GetGameTime();
    if (!force && now - g_SpSeenAt[i][team] < 0.25 && g_SpSeenAt[i][team] >= 0.0) return g_SpSeen[i][team];
    int tick = GetGameTickCount(); if (tick != g_SpTraceTick) { g_SpTraceTick = tick; g_SpTraces = 0; }
    int best = 0; float head[3], feet[3];
    head = g_SpPos[i]; head[2] += 60.0; feet = g_SpPos[i]; feet[2] += 24.0;
    for (int c = 1; c <= MaxClients && best < 2; c++) {
        if (!IsClientInGame(c) || !IsPlayerAlive(c) || GetClientTeam(c) == team || GetClientTeam(c) < 2) continue;
        float eye[3], ang[3], f[3], d[3]; GetClientEyePosition(c, eye);
        if (GetVectorDistance(eye, head, true) > 2600.0 * 2600.0) continue;
        if (!force && g_SpTraces >= cvSpTraces.IntValue) return best > 0 ? best : -1;       // out of budget: unknown, not cached
        g_SpTraces++;
        TR_TraceRayFilter(eye, head, MASK_VISIBLE, RayType_EndPoint, Tr_World);
        if (TR_DidHit()) { g_SpTraces++; TR_TraceRayFilter(eye, feet, MASK_VISIBLE, RayType_EndPoint, Tr_World); if (TR_DidHit()) continue; }
        GetClientEyeAngles(c, ang); GetAngleVectors(ang, f, NULL_VECTOR, NULL_VECTOR); SubtractVectors(head, eye, d); NormalizeVector(d, d);
        int s = GetVectorDotProduct(f, d) > 0.57 ? 2 : 1;                                     // about 110 degrees, wider than any field of view
        if (s > best) best = s;
    }
    g_SpSeenAt[i][team] = now; g_SpSeen[i][team] = best;
    return best;
}

/* Best point for client c right now, or -1 if none are defined. Always returns on time, however poor the options. */
int Spawns_Pick(int c)
{
    int team = GetClientTeam(c), n; float now = GetGameTime();
    float ep[MAXPLAYERS + 1][3], fp[MAXPLAYERS + 1][3]; int en, fn;
    for (int p = 1; p <= MaxClients; p++) {
        if (p == c || !IsClientInGame(p) || !IsPlayerAlive(p) || GetClientTeam(p) < 2) continue;
        if (GetClientTeam(p) == team) GetClientAbsOrigin(p, fp[fn++]); else GetClientAbsOrigin(p, ep[en++]);
    }
    int idx[SP_MAX]; float sc[SP_MAX];
    for (int i = 0; i < g_SpN; i++) {
        if (!Spawns_Active(i) || now < g_SpReserved[i]) continue;
        float s = GetURandomFloat() * 14.0, near = 9999.0, mate = 9999.0; bool taken;
        for (int k = 0; k < en; k++) { float d = GetVectorDistance(g_SpPos[i], ep[k]); if (d < near) near = d; }
        for (int k = 0; k < fn; k++) { float d = GetVectorDistance(g_SpPos[i], fp[k]); if (d < mate) mate = d; if (d < 50.0) taken = true; }
        if (taken || near < 60.0) continue;
        if (near < 350.0) s -= 160.0; else if (near < 550.0) s -= 60.0 * (550.0 - near) / 200.0;     // not on top of an enemy
        if (near > 1000.0 && near < 9000.0) s -= (near - 1000.0) * 0.05;                              // nor miles from the action
        if (mate < 700.0) s += 22.0; else if (mate < 9000.0) s -= FloatMin((mate - 700.0) * 0.03, 30.0);
        for (int k = 0; k < SP_DEATHS; k++) {
            float age = now - g_DeadAt[k];
            if (g_DeadAt[k] <= 0.0 || age > 7.0) continue;
            float d = GetVectorDistance(g_SpPos[i], g_DeadPos[k]);
            if (d < 450.0) s -= (g_DeadTeam[k] == team ? 34.0 : -6.0) * (1.0 - age / 7.0) * (1.0 - d / 600.0);
        }
        s += 34.0 * g_SpU[i] * float(g_SideOf[team]);                                                // towards the half this team holds
        if (g_SpArea[i] == AREA_RING) s -= 12.0;
        s += Mode_SpawnBonus(g_SpPos[i], team);
        idx[n] = i; sc[n++] = s;
    }
    if (n == 0) return Spawns_Least(c);
    // examine the strongest candidates for exposure
    int best = -1; float bs = -99999.0; int bestSight;
    for (int k = 0; k < SP_CAND * 3 && k < n; k++) {
        int m = k; for (int j = k + 1; j < n; j++) if (sc[j] > sc[m]) m = j;
        int ti = idx[k]; idx[k] = idx[m]; idx[m] = ti; float ts = sc[k]; sc[k] = sc[m]; sc[m] = ts;
        if (sc[k] <= bs) break;                                       // nothing left can beat the current best
        if (k >= SP_CAND && bestSight < 2 && best >= 0) break;
        if (!Spawns_Free(g_SpPos[idx[k]], c)) continue;
        int v = Spawns_Sight(idx[k], team);
        float s = sc[k] - (v == 2 ? 400.0 : v == 1 ? 70.0 : v < 0 ? 30.0 : 0.0);
        if (s > bs) { bs = s; best = idx[k]; bestSight = v; }
    }
    if (best < 0) return Spawns_Least(c);
    g_SpReserved[best] = now + 1.0; g_SpPicks++;
    if (bestSight == 2) g_SpInView++;
    return best;
}
static int Spawns_Least(int c)                                        // everything is taken: first active point with room, reserved or not
{
    g_SpFallback++;
    int off = GetRandomInt(0, g_SpN > 0 ? g_SpN - 1 : 0);
    for (int k = 0; k < g_SpN; k++) { int i = (k + off) % g_SpN; if (Spawns_Active(i) && Spawns_Free(g_SpPos[i], c)) return i; }
    return -1;
}
/* Match start: the walled areas behind each building first; in large matches the overflow starts in the ring. */
int Spawns_PickStart(int c)
{
    int team = GetClientTeam(c), quota = g_Large ? 14 : 99, k = g_SpStartNext[team]++, seen;
    int want = k < quota ? AREA_START : AREA_RING, nth = k < quota ? k : k - quota;
    for (int i = 0; i < g_SpN; i++) if (g_SpArea[i] == want && g_SpTeam[i] == team && seen++ == nth) return i;
    for (int i = 0; i < g_SpN; i++) if (g_SpTeam[i] == team && GetGameTime() >= g_SpReserved[i] && (g_SpArea[i] == AREA_START || (g_Large && g_SpArea[i] == AREA_RING)) && Spawns_Free(g_SpPos[i], c)) return i;
    return -1;
}
void Spawns_Place(int c, int i)
{
    float a[3]; a[1] = g_SpYaw[i];
    TeleportEntity(c, g_SpPos[i], a, view_as<float>({0.0, 0.0, 0.0}));
    g_SpReserved[i] = GetGameTime() + 1.0;
}
float FloatMin(float a, float b) { return a < b ? a : b; }
float FloatMax(float a, float b) { return a > b ? a : b; }
