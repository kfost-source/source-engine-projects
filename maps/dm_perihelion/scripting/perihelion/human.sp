/* Makes bots play less like the stock ones. The game's own bot still navigates, sees, aims and pulls the trigger; this layer gives each bot
 * a temperament and reshapes the inputs it sends and the choices it makes: how it moves in a gunfight, when it runs, holds or falls back,
 * what it does after hearing shots or dying, which routes it likes and whom it goes along with. */
enum { P_RUSHER, P_FLANKER, P_ANCHOR, P_MARKSMAN, P_ROAMER, P_COUNT };
enum { T_STRAFE, T_JUMP, T_CROUCH, T_NERVE, T_PUSH, T_HOLD, T_COUNT };     // nerve: health at which it would rather fall back
static const float TRAIT[P_COUNT][T_COUNT] = {
    {0.90, 0.30, 0.15, 12.0, 0.60, 0.00}, {0.75, 0.16, 0.22, 32.0, 0.25, 0.05}, {0.50, 0.04, 0.50, 45.0, 0.05, 0.30}, {0.55, 0.03, 0.40, 50.0, 0.00, 0.28}, {0.70, 0.12, 0.30, 30.0, 0.20, 0.10}};
enum { S_ADAD, S_WIDE, S_TAP, S_CROUCH, S_PUSH, S_BACK, S_JUMP, S_COUNT };
ConVar cvHuman;
Handle g_hHuEnemy, g_hHuRetreat, g_hHuIgnore, g_hHuLook, g_hHuHide;
int g_HuP[MAXPLAYERS + 1] = {-1, ...}, g_HuSeed[MAXPLAYERS + 1], g_HuBuddy[MAXPLAYERS + 1], g_HuStyle[MAXPLAYERS + 1], g_HuDir[MAXPLAYERS + 1], g_HuEnemy[MAXPLAYERS + 1], g_HuGun[MAXPLAYERS + 1];
float g_HuT[MAXPLAYERS + 1][T_COUNT], g_HuThink[MAXPLAYERS + 1], g_HuStyleEnd[MAXPLAYERS + 1], g_HuFlip[MAXPLAYERS + 1], g_HuDist[MAXPLAYERS + 1], g_HuJumpAt[MAXPLAYERS + 1], g_HuRunFrom[MAXPLAYERS + 1];
float g_HuRetreatNext[MAXPLAYERS + 1], g_HuIgnoreEnd[MAXPLAYERS + 1], g_HuLookAt[MAXPLAYERS + 1], g_HuLookPos[MAXPLAYERS + 1][3], g_HuHeard[MAXPLAYERS + 1], g_HuDied[MAXPLAYERS + 1], g_HuDeadPos[MAXPLAYERS + 1][3], g_HuKillerPos[MAXPLAYERS + 1][3];
float g_HuSeenAt[MAXPLAYERS + 1], g_HuSeenPos[MAXPLAYERS + 1][3], g_HuActAt[MAXPLAYERS + 1];                       // last sight of the enemy, and when to do something about losing it
float g_HuGoal[MAXPLAYERS + 1][3], g_HuGoalAt[MAXPLAYERS + 1];
bool g_HuFight[MAXPLAYERS + 1], g_HuSee[MAXPLAYERS + 1], g_HuBlockL[MAXPLAYERS + 1], g_HuBlockR[MAXPLAYERS + 1], g_HuMoving[MAXPLAYERS + 1], g_HuSkip[MAXPLAYERS + 1], g_HuRevenge[MAXPLAYERS + 1];
int g_HuCount[7];                                       // fell back, looked at shots, held, went along, chased, circled, kept the angle

void Human_Init(GameData gd)
{
    cvHuman = CreateConVar("ph_bot_human", "1", "Human-like bots: 0 stock behaviour, 1 all bots, 2 Lodge team only, 3 Diner team only (to compare).", 0, true, 0.0, true, 3.0);
    StartPrepSDKCall(SDKCall_Player); PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CCSBot::GetRecognizedEnemy"); PrepSDKCall_SetReturnInfo(SDKType_CBasePlayer, SDKPass_Pointer); g_hHuEnemy = EndPrepSDKCall();
    StartPrepSDKCall(SDKCall_Player); PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CCSBot::TryToRetreat"); PrepSDKCall_AddParameter(SDKType_Float, SDKPass_Plain); PrepSDKCall_AddParameter(SDKType_Float, SDKPass_Plain); PrepSDKCall_SetReturnInfo(SDKType_Bool, SDKPass_Plain); g_hHuRetreat = EndPrepSDKCall();
    StartPrepSDKCall(SDKCall_Player); PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CCSBot::IgnoreEnemies"); PrepSDKCall_AddParameter(SDKType_Float, SDKPass_Plain); g_hHuIgnore = EndPrepSDKCall();
    StartPrepSDKCall(SDKCall_Player); PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CCSBot::SetLookAt"); PrepSDKCall_AddParameter(SDKType_String, SDKPass_Pointer); PrepSDKCall_AddParameter(SDKType_Vector, SDKPass_ByRef); PrepSDKCall_AddParameter(SDKType_PlainOldData, SDKPass_Plain);
    PrepSDKCall_AddParameter(SDKType_Float, SDKPass_Plain); PrepSDKCall_AddParameter(SDKType_Bool, SDKPass_Plain); PrepSDKCall_AddParameter(SDKType_Float, SDKPass_Plain); PrepSDKCall_AddParameter(SDKType_Bool, SDKPass_Plain); g_hHuLook = EndPrepSDKCall();
    StartPrepSDKCall(SDKCall_Player); PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CCSBot::TryToHide"); PrepSDKCall_AddParameter(SDKType_PlainOldData, SDKPass_Plain); PrepSDKCall_AddParameter(SDKType_Float, SDKPass_Plain); PrepSDKCall_AddParameter(SDKType_Float, SDKPass_Plain);
    PrepSDKCall_AddParameter(SDKType_Bool, SDKPass_Plain); PrepSDKCall_AddParameter(SDKType_Bool, SDKPass_Plain); PrepSDKCall_SetReturnInfo(SDKType_Bool, SDKPass_Plain); g_hHuHide = EndPrepSDKCall();
    if (g_hHuEnemy == null || g_hHuRetreat == null || g_hHuIgnore == null || g_hHuLook == null || g_hHuHide == null) LogError("some bot functions were not found in this build: bots play partly stock");
}
bool Human_On(int c) { int m = cvHuman.IntValue; return m == 1 || (m > 1 && GetClientTeam(c) == m); }
void Human_Leave(int c) { g_HuP[c] = -1; g_HuDied[c] = -999.0; }
int Human_Persona(int c)
{
    if (g_HuP[c] < 0) { int r = GetRandomInt(0, 99); g_HuP[c] = r < 26 ? P_RUSHER : r < 47 ? P_FLANKER : r < 62 ? P_ANCHOR : r < 74 ? P_MARKSMAN : P_ROAMER; }
    return g_HuP[c];
}
/* A new life: same temperament, slightly different mood, new tastes. */
void Human_Spawned(int c)
{
    int p = Human_Persona(c); float now = GetGameTime();
    for (int t = 0; t < T_COUNT; t++) g_HuT[c][t] = TRAIT[p][t] * GetRandomFloat(0.75, 1.25);
    g_HuSeed[c] = GetRandomInt(1, 99999); g_HuBuddy[c] = 0; g_HuDir[c] = GetRandomInt(0, 1) ? 1 : -1; g_HuEnemy[c] = 0; g_HuFight[c] = false;
    g_HuThink[c] = g_HuStyleEnd[c] = g_HuFlip[c] = g_HuIgnoreEnd[c] = g_HuLookAt[c] = g_HuHeard[c] = g_HuGoalAt[c] = g_HuSeenAt[c] = g_HuActAt[c] = 0.0; g_HuRetreatNext[c] = now + 4.0; g_HuJumpAt[c] = now + GetRandomFloat(1.0, 8.0); g_HuRunFrom[c] = now;
    g_HuRevenge[c] = now - g_HuDied[c] < 8.0 && (p == P_RUSHER || p == P_ROAMER) && GetRandomInt(0, 99) < 55;
    if (GetRandomInt(0, 99) < 32) {                                   // go along with whoever is nearest, people included
        float me[3], best = 900.0; GetClientAbsOrigin(c, me);
        for (int m = 1; m <= MaxClients; m++) if (m != c && IsClientInGame(m) && IsPlayerAlive(m) && GetClientTeam(m) == GetClientTeam(c) && g_HuBuddy[m] != c) { float q[3]; GetClientAbsOrigin(m, q); float d = GetVectorDistance(me, q); if (d < best) { best = d; g_HuBuddy[c] = m; } }
    }
}
void Human_Died(int v, int k)
{
    g_HuDied[v] = GetGameTime(); GetClientAbsOrigin(v, g_HuDeadPos[v]);
    if (k > 0 && k <= MaxClients && IsClientInGame(k)) GetClientAbsOrigin(k, g_HuKillerPos[v]); else g_HuKillerPos[v] = g_HuDeadPos[v];
}
/* How much this bot dislikes a patrol point right now (lower is better). */
float Human_Taste(int c, int i, const float p[3])
{
    if (!Human_On(c)) return 0.0;
    float s = float(((i + 7) * g_HuSeed[c]) % 97) / 97.0 * 24.0;       // this life's private preferences, so routes differ every time
    if (GetGameTime() - g_HuDied[c] < 40.0) {
        if (g_HuRevenge[c]) { if (GetVectorDistance(p, g_HuKillerPos[c]) < 450.0) s -= 26.0; }
        else if (g_HuP[c] == P_FLANKER && GetVectorDistance(p, g_HuDeadPos[c]) < 500.0) s += 24.0;     // that way did not work
    }
    return s;
}
/* A place to go instead of patrolling: with the buddy, or stay and watch for a moment. True if handled. */
bool Human_Plan(int c, float now)
{
    if (!Human_On(c)) return false;
    int b = g_HuBuddy[c];
    if (b && (!IsClientInGame(b) || !IsPlayerAlive(b) || GetClientTeam(b) != GetClientTeam(c))) b = g_HuBuddy[c] = 0;
    if (b) {
        float q[3], me[3]; GetClientAbsOrigin(b, q); GetClientAbsOrigin(c, me);
        if (IsFakeClient(b) && now - g_HuGoalAt[b] < 8.0) q = g_HuGoal[b];
        if (GetVectorDistance(q, me) > 220.0) { Human_Go(c, q); Bot_Go(c, q); g_BotNextGoal[c] = now + GetRandomFloat(2.0, 4.0); g_HuCount[3]++; return true; }
    }
    if (g_hHuHide != null && now - g_HuGoalAt[c] < 12.0 && g_HuGoalAt[c] > 0.0 && GetURandomFloat() < g_HuT[c][T_HOLD]) {
        float t = GetRandomFloat(1.8, 3.8);
        if (SDKCall(g_hHuHide, c, 0, t, 450.0, g_HuP[c] == P_MARKSMAN, false)) { g_BotNextGoal[c] = now + t + 1.2; g_FreeNext[c] = now + t + 1.0; g_BotStill[c] = now; g_HuCount[2]++; return true; }
    }
    return false;
}
bool Human_Underway(int c, float now)                                  // still well on its way to somewhere that makes sense
{
    if (now - g_HuGoalAt[c] > 11.0 || GetVectorDistance(g_BotPos[c], g_HuGoal[c]) < 260.0) return false;
    return g_Mode != MODE_HP || g_HardN == 0 || GetVectorDistance(g_HuGoal[c], g_Hard[g_HpActive].pos) < 420.0;
}
void Human_Alone(int c) { g_HuBuddy[c] = 0; }                            // stops going along with a teammate for the rest of this life
float Human_GoalYaw(int c) { return ArcTangent2(g_HuGoal[c][1] - g_BotPos[c][1], g_HuGoal[c][0] - g_BotPos[c][0]); }
void Human_Go(int c, const float p[3]) { g_HuGoal[c] = p; g_HuGoalAt[c] = GetGameTime(); }
/* Shots draw attention: bots nearby glance towards them, a little late and not quite at the right spot. */
void Human_Fire(int s)
{
    float now = GetGameTime(); if (cvHuman.IntValue == 0 || now < g_HuHeard[s]) return;
    g_HuHeard[s] = now + 0.6; float p[3]; GetClientEyePosition(s, p); int team = GetClientTeam(s);
    for (int c = 1; c <= MaxClients; c++) {
        if (c == s || g_HuFight[c] || g_HuLookAt[c] > 0.0 || !IsClientInGame(c) || !IsFakeClient(c) || !IsPlayerAlive(c) || GetClientTeam(c) == team || !Human_On(c)) continue;
        float q[3]; GetClientEyePosition(c, q); float d = GetVectorDistance(p, q); if (d > 1100.0 || GetURandomFloat() > 0.45) continue;
        g_HuLookPos[c] = p; for (int i = 0; i < 2; i++) g_HuLookPos[c][i] += GetRandomFloat(-0.14, 0.14) * d;
        g_HuLookAt[c] = now + GetRandomFloat(0.22, 0.65);
    }
}
static int Gun(int c)                                                 // 0 rifle, 1 smg, 2 shotgun, 3 sniper, 4 pistol or knife, 5 grenade
{
    int w = GetEntPropEnt(c, Prop_Send, "m_hActiveWeapon"); if (w <= 0) return 4;
    char n[32]; GetEntityClassname(w, n, sizeof(n));
    if (StrContains(n, "grenade") != -1 || StrContains(n, "flashbang") != -1) return 5;
    if (StrEqual(n, "weapon_awp") || StrEqual(n, "weapon_scout")) return 3;
    if (StrEqual(n, "weapon_m3") || StrEqual(n, "weapon_xm1014")) return 2;
    if (StrContains(n, "mp5") != -1 || StrContains(n, "p90") != -1 || StrContains(n, "ump") != -1 || StrContains(n, "tmp") != -1 || StrContains(n, "mac10") != -1) return 1;
    static const char PIS[][] = {"knife", "glock", "usp", "p228", "deagle", "elite", "fiveseven"};
    for (int i = 0; i < sizeof(PIS); i++) if (StrContains(n, PIS[i]) != -1) return 4;
    return 0;
}
static bool SideBlocked(int c, const float me[3], const float right[3], float sg)
{
    float a[3], b[3], lo[3] = {-14.0, -14.0, 0.0}, hi[3] = {14.0, 14.0, 50.0}; a = me; a[2] += 19.0; b = a; for (int i = 0; i < 2; i++) b[i] += right[i] * sg * 28.0;
    TR_TraceHullFilter(a, b, lo, hi, MASK_PLAYERSOLID, Tr_NotSelf, c); if (TR_DidHit()) return true;
    a = b; a[2] -= 90.0; TR_TraceRayFilter(b, a, MASK_PLAYERSOLID, RayType_EndPoint, Tr_World); return !TR_DidHit();              // no floor: do not strafe off a balcony
}
static void Lost(int c, float now, const float me[3])                 // the enemy went out of sight a moment ago: what now?
{
    int p = g_HuP[c], hp = GetClientHealth(c), r = GetRandomInt(0, 99);
    int chase = p == P_RUSHER ? 75 : p == P_ROAMER ? 45 : p == P_FLANKER ? 20 : 12, circle = p == P_FLANKER ? 60 : p == P_ROAMER ? 25 : 10; if (hp < 35) { chase /= 3; circle /= 2; }
    if (r < chase) { Bot_Go(c, g_HuSeenPos[c]); g_HuCount[4]++; }
    else if (r < chase + circle) {                                     // come at the same spot from the side: the patrol point near it that is furthest off the straight line
        float best = 0.0, d[3], q[3]; int bi = -1; MakeVectorFromPoints(me, g_HuSeenPos[c], d); d[2] = 0.0; NormalizeVector(d, d);
        for (int i = 0; i < g_PatN; i++) { if (GetVectorDistance(g_PatPos[i], g_HuSeenPos[c]) > 700.0) continue; MakeVectorFromPoints(me, g_PatPos[i], q); float off = FloatAbs(q[0] * d[1] - q[1] * d[0]) * GetRandomFloat(0.6, 1.0); if (off > best && off < 900.0) { best = off; bi = i; } }
        if (bi < 0) return; Bot_Go(c, g_PatPos[bi]); g_HuCount[5]++;
    } else { g_HuCount[6]++; return; }
    g_BotNextGoal[c] = now + GetRandomFloat(2.5, 4.5); g_BotStill[c] = now; g_HuFight[c] = false; g_HuSeenAt[c] = 0.0;
}
static void Think(int c, float now, const float ang[3])               // ten times a second, spread over the ticks
{
    g_HuThink[c] = now + 0.1; g_HuFight[c] = Bot_Attacking(c); g_HuGun[c] = Gun(c);
    g_HuSkip[c] = g_HuGun[c] == 5 || GetEntityMoveType(c) == MOVETYPE_LADDER;
    if (g_HuIgnoreEnd[c] > 0.0 && now >= g_HuIgnoreEnd[c]) { g_HuIgnoreEnd[c] = 0.0; SDKCall(g_hHuIgnore, c, 0.0); }                // enough hiding: enemies count again
    if (g_HuLookAt[c] > 0.0 && now >= g_HuLookAt[c]) {
        g_HuLookAt[c] = 0.0;
        if (!g_HuFight[c] && g_hHuLook != null) { SDKCall(g_hHuLook, c, "gunfire", g_HuLookPos[c], 1, GetRandomFloat(0.35, 0.9), false, 8.0, false); g_HuCount[1]++; }
    }
    g_HuSee[c] = false; if (!g_HuFight[c]) { g_HuEnemy[c] = 0; return; }
    int e = SDKCall(g_hHuEnemy, c); g_HuEnemy[c] = e; if (e <= 0 || e > MaxClients || !IsClientInGame(e) || !IsPlayerAlive(e)) return;
    float me[3], eye[3], q[3], r[3], f[3]; GetClientAbsOrigin(c, me); GetClientEyePosition(c, eye); GetClientEyePosition(e, q); g_HuDist[c] = GetVectorDistance(eye, q);
    TR_TraceRayFilter(eye, q, MASK_VISIBLE, RayType_EndPoint, Tr_World); g_HuSee[c] = !TR_DidHit();
    f = ang; f[0] = 0.0; GetAngleVectors(f, NULL_VECTOR, r, NULL_VECTOR); g_HuBlockR[c] = SideBlocked(c, me, r, 1.0); g_HuBlockL[c] = SideBlocked(c, me, r, -1.0);
    if (g_HuSee[c]) { g_HuSeenAt[c] = now; GetClientAbsOrigin(e, g_HuSeenPos[c]); g_HuActAt[c] = 0.0; }
    else if (g_HuSeenAt[c] > 0.0) {
        if (g_HuActAt[c] == 0.0) g_HuActAt[c] = now + (g_HuP[c] == P_RUSHER ? GetRandomFloat(0.25, 0.8) : g_HuP[c] == P_ANCHOR || g_HuP[c] == P_MARKSMAN ? GetRandomFloat(1.4, 3.2) : GetRandomFloat(0.6, 1.7));
        else if (now >= g_HuActAt[c]) { g_HuActAt[c] = now + GetRandomFloat(2.0, 4.0); Lost(c, now, me); }
        return;
    }
    int hp = GetClientHealth(c);
    if (float(hp) < g_HuT[c][T_NERVE] && now > g_HuRetreatNext[c] && g_HuDist[c] > 220.0) {
        g_HuRetreatNext[c] = now + GetRandomFloat(9.0, 16.0);
        if (GetRandomInt(0, 99) < 65 && SDKCall(g_hHuRetreat, c, 900.0, 2.0)) { g_HuIgnoreEnd[c] = now + GetRandomFloat(1.1, 1.9); g_BotNextGoal[c] = now + 3.0; g_BotStill[c] = now; g_HuCount[0]++; g_HuFight[c] = false; }
    }
}
static void Roll(int c, float now)                                    // how to play the next second of this fight
{
    float d = g_HuDist[c], w[S_COUNT], sum; int g = g_HuGun[c], hp = GetClientHealth(c);
    w[S_ADAD] = g_HuT[c][T_STRAFE]; w[S_WIDE] = 0.35 + 0.3 * g_HuT[c][T_STRAFE]; w[S_TAP] = d > 550.0 ? 1.1 : 0.12; w[S_CROUCH] = d > 220.0 && d < 1000.0 ? g_HuT[c][T_CROUCH] : 0.05;
    w[S_PUSH] = d > 200.0 && d < 900.0 ? g_HuT[c][T_PUSH] : 0.0; w[S_BACK] = hp < 40 ? 0.35 : d < 160.0 ? 0.25 : 0.03; w[S_JUMP] = d < 480.0 ? g_HuT[c][T_JUMP] : 0.0;
    if (g == 2) { w[S_PUSH] += d > 180.0 ? 1.2 : 0.2; w[S_TAP] = w[S_CROUCH] = 0.0; } else if (g == 3) { w[S_ADAD] *= 0.3; w[S_TAP] = 2.0; w[S_JUMP] = w[S_PUSH] = 0.0; } else if (g == 1) { w[S_TAP] *= 0.5; w[S_ADAD] += 0.3; w[S_PUSH] += 0.15; }
    for (int i = 0; i < S_COUNT; i++) sum += w[i];
    float x = GetURandomFloat() * sum; int s; for (; s < S_COUNT - 1; s++) { x -= w[s]; if (x <= 0.0) break; }
    g_HuStyle[c] = s; g_HuStyleEnd[c] = now + GetRandomFloat(0.7, 1.9); g_HuFlip[c] = 0.0; g_HuMoving[c] = true;
}
/* Every bot input passes through here. */
bool Human_Cmd(int c, int &buttons, float vel[3], const float ang[3])
{
    float now = GetGameTime();
    if (Bot_Free(c, now, buttons, vel, ang)) return true;
    if (g_State != ST_LIVE || !Human_On(c) || g_HuP[c] < 0 || g_hBotStop.BoolValue) return false;
   
    if (now >= g_HuThink[c]) Think(c, now, ang);
    if (g_HuSkip[c]) return false;
    bool ground = (GetEntityFlags(c) & FL_ONGROUND) != 0;
    if (!g_HuFight[c] || !g_HuSee[c]) {
        float sp = SquareRoot(vel[0] * vel[0] + vel[1] * vel[1]);
        if (sp < 20.0) {
            g_HuRunFrom[c] = now;
            if (!g_HuFight[c] || g_HuSeenAt[c] == 0.0) return false;
            if (now >= g_HuFlip[c]) {                                  // peek and shuffle at the corner instead of freezing
                g_HuMoving[c] = GetURandomFloat() < 0.35 + 0.45 * g_HuT[c][T_STRAFE]; g_HuFlip[c] = now + (g_HuMoving[c] ? GetRandomFloat(0.14, 0.42) : GetRandomFloat(0.2, 0.7)); g_HuDir[c] = -g_HuDir[c];
            }
            if (!g_HuMoving[c] || (g_HuDir[c] > 0 ? g_HuBlockR[c] : g_HuBlockL[c])) return false;
            buttons &= ~IN_SPEED; buttons |= g_HuDir[c] > 0 ? IN_MOVERIGHT : IN_MOVELEFT; vel[0] = 0.0; vel[1] = 230.0 * float(g_HuDir[c]); return true;
        }
        if ((g_HuP[c] == P_ANCHOR || g_HuP[c] == P_MARKSMAN) && (g_HuSeed[c] + RoundToFloor(now / 5.0)) % 3 == 0) return false;     // the careful ones still creep now and then
        bool ch; if (buttons & IN_SPEED) { buttons &= ~IN_SPEED; ch = true; }                         // people run between fights
        if (sp < 240.0) { vel[0] *= 250.0 / sp; vel[1] *= 250.0 / sp; ch = true; }
        if (now >= g_HuJumpAt[c] && now - g_HuRunFrom[c] > 1.2 && ground) { g_HuJumpAt[c] = now + GetRandomFloat(6.0, 18.0) / FloatMax(0.1, g_HuT[c][T_JUMP] * 3.5); buttons |= IN_JUMP; ch = true; }
        return ch;
    }
    if (now >= g_HuStyleEnd[c]) Roll(c, now);
    int s = g_HuStyle[c]; float side, fwd = vel[0]; bool fire = true;
    if (now >= g_HuFlip[c]) {
        bool first = g_HuFlip[c] == 0.0;
        if (s == S_TAP) { g_HuMoving[c] = !g_HuMoving[c]; if (!g_HuMoving[c]) g_HuFlip[c] = now + (g_HuGun[c] == 3 ? GetRandomFloat(0.45, 0.9) : GetRandomFloat(0.25, 0.6)); else { g_HuFlip[c] = now + GetRandomFloat(0.22, 0.5); if (GetRandomInt(0, 2)) g_HuDir[c] = -g_HuDir[c]; } }
        else { g_HuFlip[c] = now + (s == S_ADAD ? GetRandomFloat(0.16, 0.44) : GetRandomFloat(0.42, 1.0)); if (!first || GetRandomInt(0, 1)) g_HuDir[c] = -g_HuDir[c]; }
        if (first && s == S_JUMP && ground) buttons |= IN_JUMP;
    }
    if (g_HuDir[c] > 0 ? g_HuBlockR[c] : g_HuBlockL[c]) g_HuDir[c] = -g_HuDir[c];
    bool stuck = g_HuBlockL[c] && g_HuBlockR[c];
    side = stuck ? 0.0 : 250.0 * float(g_HuDir[c]);
    switch (s) {
        case S_TAP: { if (g_HuMoving[c]) { fire = g_HuDist[c] < 500.0; } else { side = 0.0; fwd = 0.0; } }      // step, stop, shoot
        case S_CROUCH: { side *= 0.35; fwd = 0.0; buttons |= IN_DUCK; }
        case S_PUSH: { fwd = 250.0; side *= 0.6; }
        case S_BACK: { fwd = -220.0; }
    }
    if (s != S_CROUCH) buttons &= ~IN_DUCK;
    if (!fire) buttons &= ~IN_ATTACK;
    buttons &= ~(IN_SPEED | IN_MOVELEFT | IN_MOVERIGHT | IN_FORWARD | IN_BACK);
    if (side > 0.0) buttons |= IN_MOVERIGHT; else if (side < 0.0) buttons |= IN_MOVELEFT;
    if (fwd > 0.0) buttons |= IN_FORWARD; else if (fwd < 0.0) buttons |= IN_BACK;
    vel[0] = fwd; vel[1] = side; return true;
}
