/* Dev only: stages repeatable situations for automated tests. Never ship this with a live server. */
#include <sourcemod>
#include <sdktools>
#include <sdkhooks>
#include <cstrike>
#pragma semicolon 1
#pragma newdecls required
public Plugin myinfo = { name = "phtest", author = "dm_perihelion", description = "dev test harness", version = "1", url = "" };

int g_Aim[MAXPLAYERS + 1];             // forced target (userid), 0 = normal AI
float g_FireAt[MAXPLAYERS + 1];
bool g_Hold[MAXPLAYERS + 1];           // stand still
int g_Strafe[MAXPLAYERS + 1];
bool g_DieAfterThrow;

public void OnPluginStart()
{
    RegServerCmd("pt_stage", Cmd_Stage, "pt_stage <weapon> <dist> <delay> <strafe>: put a bot in front of the human and let it kill them");
    RegServerCmd("pt_free", Cmd_Free, "return all bots to normal");
    RegServerCmd("pt_human", Cmd_Human, "print state of the human client");
    RegServerCmd("pt_mass", Cmd_Mass, "pt_mass <n>: one enemy kills the human and n-1 bots on the same tick");
    RegServerCmd("pt_slay", Cmd_Slay, "the human dies to world damage");
    RegServerCmd("pt_cam", Cmd_Cam, "pt_cam x y z pitch yaw: put the human's free camera there");
    RegServerCmd("pt_panels", Cmd_Panels, "close all client menus");
    RegServerCmd("pt_los", Cmd_Los, "pt_los <viewers file> <targets file> <out file>: bullet lines between two point lists (files in the SourceMod data folder)");
    RegServerCmd("pt_blocked", Cmd_Blocked, "pt_blocked: nav areas the engine treats as blocked");
    RegServerCmd("pt_stand", Cmd_Stand, "pt_stand <points file> <out file>: 0 no room, 1 crouching only, 2 standing");
    RegServerCmd("pt_put", Cmd_Put, "pt_put <team> <n> <x> <y> <z>: n living bots of the team stand there, the rest of the team is parked at its first position of the match");
    RegServerCmd("pt_admin", Cmd_Admin, "pt_admin: give the human admin rights until they leave");
    RegServerCmd("pt_trace", Cmd_Trace, "pt_trace <ticks>: log the inputs of one roaming bot");
    RegServerCmd("pt_habits", Cmd_Habits, "pt_habits: how the bots have been moving since the last call");
    RegServerCmd("pt_link", Cmd_Link, "pt_link <file> <out>: can a player get from a to b? Lines of ax ay az bx by bz; 2 walking or dropping, 1 with a jump, 0 no");
    RegServerCmd("pt_swap", Cmd_Swap, "pt_swap: every bot changes sides, for telling the map's balance from the bots' own");
    RegServerCmd("pt_give", Cmd_Give, "pt_give <userid> <weapon>");
}
public bool Tr_NoPlayers(int e, int m)                               // what bots can shoot out, open or push aside does not count
{
    if (e == 0) return true; if (e <= MaxClients) return false;
    char n[32]; GetEntityClassname(e, n, sizeof(n)); return StrContains(n, "breakable") == -1 && StrContains(n, "door") == -1 && StrContains(n, "prop_physics") == -1;
}
/* Across the edge between two nav areas: level at the height of a (or of b when climbing), first on foot over steps, then with a crouched jump, and down to the floor. */
public Action Cmd_Link(int a)
{
    char x[2][64], l[128], q[6][16], p[PLATFORM_MAX_PATH]; for (int i = 0; i < 2; i++) GetCmdArg(i + 1, x[i], 64);
    BuildPath(Path_SM, p, sizeof(p), "data/%s", x[0]); File f = OpenFile(p, "r"); if (f == null) { PrintToServer("no %s", p); return Plugin_Handled; }
    BuildPath(Path_SM, p, sizeof(p), "data/%s", x[1]); File o = OpenFile(p, "w");
    float lo[3] = {-15.0, -15.0, 0.0}, up[3] = {15.0, 15.0, 71.0}, low[3] = {15.0, 15.0, 53.0};
    while (f.ReadLine(l, sizeof(l))) {
        if (ExplodeString(l, " ", q, 6, 16) < 6) continue;
        float s[3], e[3]; for (int i = 0; i < 3; i++) { s[i] = StringToFloat(q[i]); e[i] = StringToFloat(q[i + 3]); }
        float u[3], g[3]; u = s; u[2] += 34.0; g = s; g[2] -= 20.0; TR_TraceHullFilter(u, g, lo, low, MASK_PLAYERSOLID, Tr_NoPlayers); if (!TR_StartSolid()) { TR_GetEndPosition(s); s[2] += 0.5; }      // the floor itself, also on a slope
        int r = 0; float got = 9999.0, bz = e[2], top = s[2];
        for (int m = 0; m < 4 && !r; m++) {                               // upright over a step, crouched over a step, crouched flat, then the jump
            int k = m > 0 ? 1 : 0; float h = m == 3 ? 60.0 : m == 2 ? 3.0 : 19.0; if (bz > top + h) continue;
            float b[3], c[3]; b = s; b[2] = top + h; c = e; c[2] = top + h;
            TR_TraceHullFilter(s, b, lo, k ? low : up, MASK_PLAYERSOLID, Tr_NoPlayers); if (TR_DidHit() && TR_GetFraction() < 0.98 && m < 3) continue;
            TR_GetEndPosition(b); c[2] = b[2]; TR_TraceHullFilter(b, c, lo, k ? low : up, MASK_PLAYERSOLID, Tr_NoPlayers); if (TR_DidHit()) continue;
            b = c; b[2] = bz - 200.0; TR_TraceHullFilter(c, b, lo, k ? low : up, MASK_PLAYERSOLID, Tr_NoPlayers); TR_GetEndPosition(b); got = b[2];
            if (FloatAbs(got - bz) < 26.0) r = m == 3 ? 1 : 2;
        }
        o.WriteLine("%d %.0f", r, got);
    }
    delete f; delete o; PrintToServer("links checked"); return Plugin_Handled;
}
public Action Cmd_Swap(int a) { int n; for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && IsFakeClient(c) && GetClientTeam(c) > 1) { CS_SwitchTeam(c, 5 - GetClientTeam(c)); n++; } PrintToServer("swapped %d", n); return Plugin_Handled; }
int Human() { for (int i = 1; i <= MaxClients; i++) if (IsClientInGame(i) && !IsFakeClient(i)) return i; return 0; }
void Equip(int c, const char[] w)
{
    for (int s = 0; s < 5; s++) { int e; while ((e = GetPlayerWeaponSlot(c, s)) != -1) { RemovePlayerItem(c, e); RemoveEntity(e); } }
    if (!StrEqual(w, "weapon_knife")) GivePlayerItem(c, "weapon_knife");
    int e = GivePlayerItem(c, w);
    if (e > 0) SetEntPropEnt(c, Prop_Send, "m_hActiveWeapon", e);
}
public Action Cmd_Stage(int a)
{
    char w[32], x[16];
    GetCmdArg(1, w, sizeof(w));
    GetCmdArg(2, x, sizeof(x)); float dist = StringToFloat(x);
    GetCmdArg(3, x, sizeof(x)); float delay = StringToFloat(x);
    GetCmdArg(4, x, sizeof(x)); int strafe = StringToInt(x);
    GetCmdArg(5, x, sizeof(x)); g_DieAfterThrow = StringToInt(x) != 0;
    int h = Human(), b = 0;
    if (!h || !IsPlayerAlive(h)) { PrintToServer("no living human"); return Plugin_Handled; }
    for (int i = 1; i <= MaxClients; i++) if (IsClientInGame(i) && IsFakeClient(i) && IsPlayerAlive(i) && GetClientTeam(i) > 1 && GetClientTeam(i) != GetClientTeam(h) && !g_Aim[i]) { b = i; break; }
    if (!b) { PrintToServer("no enemy bot"); return Plugin_Handled; }
    // look for open floor around the human
    float o[3], p[3], m[3] = {-16.0, -16.0, 0.0}, M[3] = {16.0, 16.0, 72.0}, best[3], bestd;
    GetClientAbsOrigin(h, o);
    for (int k = 0; k < 24; k++) {
        float an[3], f[3], from[3]; an[1] = k * 15.0;
        GetAngleVectors(an, f, NULL_VECTOR, NULL_VECTOR);
        from = o; from[2] += 8.0;
        for (int j = 0; j < 3; j++) p[j] = from[j] + f[j] * dist;
        TR_TraceHullFilter(from, p, m, M, MASK_PLAYERSOLID, NoPlayers);
        float e[3]; TR_GetEndPosition(e);
        float d = GetVectorDistance(from, e);
        if (d > bestd) { bestd = d; best = e; }
    }
    float ang[3], dir[3]; SubtractVectors(o, best, dir); GetVectorAngles(dir, ang); ang[0] = 0.0;
    Equip(b, w);
    TeleportEntity(b, best, ang, NULL_VECTOR);
    ang[1] += 180.0; TeleportEntity(h, NULL_VECTOR, ang, NULL_VECTOR);
    SetEntityHealth(h, StrEqual(w, "weapon_hegrenade") ? 5 : 100);
    g_Aim[b] = GetClientUserId(h); g_FireAt[b] = GetGameTime() + delay; g_Strafe[b] = strafe; g_Hold[b] = !strafe;
    PrintToServer("stage: bot %N (%d) weapon %s at %.0f units", b, GetClientUserId(b), w, bestd);
    return Plugin_Handled;
}
public void OnEntityCreated(int e, const char[] cls)
{
    if (g_DieAfterThrow && StrEqual(cls, "hegrenade_projectile")) { g_DieAfterThrow = false; CreateTimer(0.25, KillThrower); }
}
public Action KillThrower(Handle t) { for (int i = 1; i <= MaxClients; i++) if (g_Aim[i] && IsClientInGame(i) && IsPlayerAlive(i)) ForcePlayerSuicide(i); return Plugin_Stop; }
public bool NoPlayers(int e, int m) { return e > MaxClients || e == 0; }
public Action Cmd_Free(int a) { for (int i = 0; i <= MaxClients; i++) { g_Aim[i] = 0; g_Hold[i] = false; } return Plugin_Handled; }
public Action Cmd_Give(int a)
{
    char x[32]; GetCmdArg(1, x, sizeof(x)); int c = GetClientOfUserId(StringToInt(x)); GetCmdArg(2, x, sizeof(x));
    if (c && IsPlayerAlive(c)) Equip(c, x);
    return Plugin_Handled;
}
public Action Cmd_Slay(int a) { int h = Human(); if (h && IsPlayerAlive(h)) SDKHooks_TakeDamage(h, 0, 0, 500.0, DMG_FALL); return Plugin_Handled; }
public Action Cmd_Mass(int a)
{
    char x[8]; GetCmdArg(1, x, sizeof(x)); int n = StringToInt(x), h = Human(), k = 0;
    if (!h || !IsPlayerAlive(h)) { PrintToServer("no living human"); return Plugin_Handled; }
    for (int i = 1; i <= MaxClients; i++) if (IsClientInGame(i) && IsPlayerAlive(i) && GetClientTeam(i) > 1 && GetClientTeam(i) != GetClientTeam(h)) { k = i; break; }
    if (!k) { PrintToServer("no enemy"); return Plugin_Handled; }
    int done = 1; float t = GetEngineTime();
    SDKHooks_TakeDamage(h, k, k, 500.0, DMG_BULLET, -1, NULL_VECTOR, NULL_VECTOR, false);        // through the hooks, so spawn protection counts
    for (int i = 1; i <= MaxClients && done < n; i++) if (i != h && IsClientInGame(i) && IsPlayerAlive(i) && GetClientTeam(i) == GetClientTeam(h)) { SDKHooks_TakeDamage(i, k, k, 500.0, DMG_BULLET, -1, NULL_VECTOR, NULL_VECTOR, false); done++; }
    PrintToServer("killed %d players on one tick by %N in %.2f ms", done, k, (GetEngineTime() - t) * 1000.0);
    return Plugin_Handled;
}
public Action Cmd_Cam(int a)
{
    int h = 0; for (int i = 1; i <= MaxClients; i++) if (IsClientInGame(i) && !IsFakeClient(i)) h = i;
    if (!h) return Plugin_Handled;
    if (!IsPlayerAlive(h)) { PrintToServer("cam: human is not alive"); return Plugin_Handled; }
    float p[3], r[3]; char x[16];
    for (int i = 0; i < 3; i++) { GetCmdArg(i + 1, x, sizeof(x)); p[i] = StringToFloat(x); }
    for (int i = 0; i < 2; i++) { GetCmdArg(i + 4, x, sizeof(x)); r[i] = StringToFloat(x); }
    SetEntityMoveType(h, MOVETYPE_NOCLIP); SetEntProp(h, Prop_Data, "m_takedamage", 0); p[2] -= 64.0;
    TeleportEntity(h, p, r, view_as<float>({0.0, 0.0, 0.0}));
    return Plugin_Handled;
}
public Action Cmd_Panels(int a)
{
    int h = Human(); if (!h) return Plugin_Handled;
    char p[][] = {"info", "team", "class_ct", "class_ter", "specgui", "specmenu"};
    for (int i = 0; i < sizeof(p); i++) ShowVGUIPanel(h, p[i], _, false);
    return Plugin_Handled;
}
public Action Cmd_Human(int a)
{
    int h = Human();
    if (!h) { PrintToServer("none"); return Plugin_Handled; }
    float o[3]; GetClientAbsOrigin(h, o);
    char ws[200]; for (int k = 0; k < 5; k++) { int w = GetPlayerWeaponSlot(h, k); if (w > 0) { char n[32]; GetEntityClassname(w, n, sizeof(n)); Format(ws, sizeof(ws), "%s %s", ws, n[7]); } }
    PrintToServer("weapons%s", ws);
    int gun = GetEntPropEnt(h, Prop_Send, "m_hActiveWeapon"), rr, gg, bb, aa; GetEntityRenderColor(h, rr, gg, bb, aa);
    PrintToServer("clip=%d ready=%.2f protected=%d buttons=%d", gun > 0 ? GetEntProp(gun, Prop_Send, "m_iClip1") : -1, gun > 0 ? GetEntPropFloat(gun, Prop_Send, "m_flNextPrimaryAttack") - GetGameTime() : 0.0, bb == 110, GetClientButtons(h));
    PrintToServer("alive=%d team=%d hp=%d pos=%.0f %.0f %.0f obs=%d view=%d time=%.2f", IsPlayerAlive(h), GetClientTeam(h), GetClientHealth(h), o[0], o[1], o[2], GetEntProp(h, Prop_Send, "m_iObserverMode"), GetEntPropEnt(h, Prop_Data, "m_hViewEntity"), GetGameTime());
    return Plugin_Handled;
}
public Action OnPlayerRunCmd(int c, int &buttons, int &impulse, float vel[3], float ang[3], int &weapon, int &sub, int &cmd, int &tick, int &seed, int mouse[2])
{
    if (!g_Aim[c] || !IsPlayerAlive(c)) return Plugin_Continue;
    int t = GetClientOfUserId(g_Aim[c]);
    if (!t || !IsPlayerAlive(t)) { g_Aim[c] = 0; return Plugin_Continue; }
    float e[3], q[3], d[3]; GetClientEyePosition(c, e); GetClientEyePosition(t, q); q[2] -= 6.0;
    SubtractVectors(q, e, d); float dist = GetVectorLength(d); GetVectorAngles(d, d);
    float left = g_FireAt[c] - GetGameTime();
    if (left > 0.4) d[1] += 18.0 * Sine(GetGameTime() * 2.0);          // look around first so the clip has motion
    ang = d; TeleportEntity(c, NULL_VECTOR, d, NULL_VECTOR);
    buttons = 0; vel[0] = vel[1] = 0.0;
    if (g_Strafe[c]) vel[1] = Sine(GetGameTime() * 3.0) > 0.0 ? 250.0 : -250.0;
    char w[32]; GetClientWeapon(c, w, sizeof(w));
    if (StrEqual(w, "weapon_awp") || StrEqual(w, "weapon_scout")) {
        if (left < 1.4 && GetEntProp(c, Prop_Send, "m_iFOV") == 0 && RoundToFloor(GetGameTime() * 10.0) % 4 == 0) buttons |= IN_ATTACK2;
    }
    if (StrEqual(w, "weapon_hegrenade")) {
        ang[0] -= dist * 0.02; TeleportEntity(c, NULL_VECTOR, ang, NULL_VECTOR);
        if (left < 0.6 && left > 0.0) buttons |= IN_ATTACK;             // pull the pin, then let go
        return Plugin_Changed;
    }
    if (left <= 0.0) {
        if (StrEqual(w, "weapon_knife") && dist > 55.0) vel[0] = 250.0;
        if (RoundToFloor(GetGameTime() * 20.0) % 2 == 0) buttons |= IN_ATTACK;
    }
    return Plugin_Changed;
}

static int ReadPoints(const char[] name, ArrayList l)
{
    char p[PLATFORM_MAX_PATH], b[64], q[3][16]; BuildPath(Path_SM, p, sizeof(p), "data/%s", name); File f = OpenFile(p, "r"); if (f == null) return 0;
    while (f.ReadLine(b, sizeof(b))) { if (ExplodeString(b, " ", q, 3, 16) < 3) continue; float v[3]; for (int i = 0; i < 3; i++) v[i] = StringToFloat(q[i]); l.PushArray(v); }
    delete f; return l.Length;
}
public bool Tr_WorldOnly(int e, int mask) { return e == 0 || e > MaxClients; }
public Action Cmd_Los(int a)                                          // writes "viewer target" index pairs that see each other
{
    char x[3][64]; for (int i = 0; i < 3; i++) GetCmdArg(i + 1, x[i], 64);
    ArrayList A = new ArrayList(3), B = new ArrayList(3); int n = ReadPoints(x[0], A), m = ReadPoints(x[1], B), hits;
    char p[PLATFORM_MAX_PATH]; BuildPath(Path_SM, p, sizeof(p), "data/%s", x[2]); File o = OpenFile(p, "w"); float s[3], t[3], t0 = GetEngineTime();
    for (int i = 0; i < n; i++) { A.GetArray(i, s); for (int j = 0; j < m; j++) { B.GetArray(j, t); TR_TraceRayFilter(s, t, MASK_SHOT, RayType_EndPoint, Tr_WorldOnly); if (!TR_DidHit()) { hits++; o.WriteLine("%d %d", i, j); } } }
    delete o; delete A; delete B; PrintToServer("los %d x %d = %d lines, %d open, %.0f ms", n, m, n * m, hits, (GetEngineTime() - t0) * 1000.0); return Plugin_Handled;
}

public Action Cmd_Blocked(int a)
{
    GameData gd = new GameData("perihelion.games"); Address l = gd.GetAddress("TheNavAreas"); delete gd;
    int n = LoadFromAddress(l + view_as<Address>(12), NumberType_Int32), b; Address list = LoadFromAddress(l, NumberType_Int32); char o[1000];
    for (int i = 0; i < n; i++) {
        Address ar = LoadFromAddress(list + view_as<Address>(i * 4), NumberType_Int32);
        int t = LoadFromAddress(ar + view_as<Address>(0x3a), NumberType_Int8) & 0xff, c = LoadFromAddress(ar + view_as<Address>(0x3b), NumberType_Int8) & 0xff;
        if (!t && !c) continue;
        b++; Format(o, sizeof(o), "%s (%.0f %.0f %d%d)", o, view_as<float>(LoadFromAddress(ar + view_as<Address>(44), NumberType_Int32)), view_as<float>(LoadFromAddress(ar + view_as<Address>(48), NumberType_Int32)), t, c);
    }
    PrintToServer("%d of %d areas blocked:%s", b, n, o); return Plugin_Handled;
}

public Action Cmd_Stand(int a)                                        // the hull starts on the floor under each point
{
    char x[2][64]; for (int i = 0; i < 2; i++) GetCmdArg(i + 1, x[i], 64);
    ArrayList A = new ArrayList(3); int n = ReadPoints(x[0], A); char p[PLATFORM_MAX_PATH]; BuildPath(Path_SM, p, sizeof(p), "data/%s", x[1]); File o = OpenFile(p, "w");
    float lo[3] = {-16.0, -16.0, 0.0}, stand[3] = {16.0, 16.0, 72.0}, duck[3] = {16.0, 16.0, 54.0}, flat[3] = {16.0, 16.0, 1.0}, v[3], u[3], g[3];
    for (int i = 0; i < n; i++) {
        A.GetArray(i, v); u = v; u[2] += 30.0; g = v; g[2] -= 30.0; TR_TraceHullFilter(u, g, lo, flat, MASK_PLAYERSOLID, Tr_WorldOnly); TR_GetEndPosition(g); g[2] += 0.5;
        TR_TraceHullFilter(g, g, lo, stand, MASK_PLAYERSOLID, Tr_WorldOnly); int r = 2;
        if (TR_DidHit()) { TR_TraceHullFilter(g, g, lo, duck, MASK_PLAYERSOLID, Tr_WorldOnly); r = TR_DidHit() ? 0 : 1; }
        o.WriteLine("%d %.0f %.0f %.0f", r, g[0], g[1], g[2]);
    }
    delete o; delete A; return Plugin_Handled;
}

float g_Park[MAXPLAYERS + 1][3]; bool g_Parked[MAXPLAYERS + 1];
public Action Cmd_Put(int a)
{
    char x[16]; float p[3], q[3]; GetCmdArg(1, x, 16); int team = StringToInt(x); GetCmdArg(2, x, 16); int n = StringToInt(x), k; for (int i = 0; i < 3; i++) { GetCmdArg(3 + i, x, 16); p[i] = StringToFloat(x); }
    for (int c = 1; c <= MaxClients; c++) {
        if (!IsClientInGame(c) || !IsFakeClient(c) || !IsPlayerAlive(c) || GetClientTeam(c) != team) continue;
        if (!g_Parked[c]) { GetClientAbsOrigin(c, g_Park[c]); g_Parked[c] = true; }
        if (k < n) { q = p; q[0] += Cosine(1.57 * k) * 44.0 * (team == 2 ? 1.0 : 2.0); q[1] += Sine(1.57 * k) * 44.0 * (team == 2 ? 1.0 : 2.0); q[2] += 2.0; k++; } else q = g_Park[c];
        TeleportEntity(c, q, NULL_VECTOR, view_as<float>({0.0, 0.0, 0.0}));
    }
    PrintToServer("put %d", k); return Plugin_Handled;
}

/* Playing habits of the bots, from the inputs they really send. Out of a fight and in one are counted apart. */
int g_hSlow[9], g_hTrace, g_hTraceC; int g_hN[2], g_hStop[2], g_hWalk[2], g_hRun[2], g_hDuck[2], g_hJump[2], g_hFlip[2], g_hShotMove, g_hShot, g_hBtn[MAXPLAYERS + 1], g_hSide[MAXPLAYERS + 1]; float g_hTurn[2], g_hYaw[MAXPLAYERS + 1]; Handle g_hAtk;
public void OnPlayerRunCmdPost(int c, int buttons, int impulse, const float vel[3], const float angles[3], int weapon, int subtype, int cmdnum, int tickcount, int seed, const int mouse[2])
{
    if (!IsFakeClient(c) || !IsPlayerAlive(c)) return;
    if (g_hAtk == null) { GameData gd = new GameData("perihelion.games"); StartPrepSDKCall(SDKCall_Player); PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CCSBot::IsAttacking"); PrepSDKCall_SetReturnInfo(SDKType_Bool, SDKPass_Plain); g_hAtk = EndPrepSDKCall(); delete gd; }
    int k = SDKCall(g_hAtk, c) ? 1 : 0; float v[3]; GetEntPropVector(c, Prop_Data, "m_vecAbsVelocity", v); v[2] = 0.0; float sp = GetVectorLength(v);
    if (!k && sp >= 20.0 && sp < 145.0) { float inp = SquareRoot(vel[0] * vel[0] + vel[1] * vel[1]); int why = !(GetEntityFlags(c) & FL_ONGROUND) ? 0 : (buttons & IN_SPEED) ? 1 : (buttons & IN_DUCK) ? 2 : inp < 20.0 ? 3 : inp < 200.0 ? 4 : GetEntPropFloat(c, Prop_Send, "m_flStamina") > 0.0 ? 5 : GetEntPropFloat(c, Prop_Send, "m_flVelocityModifier") < 0.95 ? 6 : GetEntPropFloat(c, Prop_Data, "m_flMaxspeed") < 200.0 ? 7 : 8; g_hSlow[why]++; }
    if (g_hTrace > 0 && c == g_hTraceC && !(tickcount % 4)) { g_hTrace -= 4; float o[3]; GetClientAbsOrigin(c, o); PrintToServer("t%d in %.0f,%.0f btn %x speed %.0f max %.0f yaw %.0f at %.0f %.0f %.0f", tickcount, vel[0], vel[1], buttons, sp, GetEntPropFloat(c, Prop_Data, "m_flMaxspeed"), angles[1], o[0], o[1], o[2]); }
    g_hN[k]++; if (sp < 20.0) g_hStop[k]++; else if (sp < 145.0) g_hWalk[k]++; else g_hRun[k]++;
    if (buttons & IN_DUCK) g_hDuck[k]++; if ((buttons & IN_JUMP) && !(g_hBtn[c] & IN_JUMP)) g_hJump[k]++;
    if ((buttons & IN_ATTACK) && !(g_hBtn[c] & IN_ATTACK)) { g_hShot++; if (sp > 60.0) g_hShotMove++; }
    float r[3]; GetAngleVectors(angles, NULL_VECTOR, r, NULL_VECTOR); float sd = GetVectorDotProduct(v, r); int side = sd > 60.0 ? 1 : sd < -60.0 ? -1 : 0;
    if (side && g_hSide[c] && side != g_hSide[c]) g_hFlip[k]++; if (side) g_hSide[c] = side;
    float dy = angles[1] - g_hYaw[c]; while (dy > 180.0) dy -= 360.0; while (dy < -180.0) dy += 360.0; g_hTurn[k] += FloatAbs(dy); g_hYaw[c] = angles[1]; g_hBtn[c] = buttons;
}
public Action Cmd_Habits(int a)
{
    for (int k = 0; k < 2; k++) if (g_hN[k]) { float n = float(g_hN[k]), secs = n * GetTickInterval(); PrintToServer("%s %.0f bot-s: stopped %.0f%% walking %.0f%% running %.0f%% crouched %.0f%% | per bot-minute: jumps %.1f, strafe changes %.1f, view turn %.0f deg/s", k ? "FIGHT" : "ROAM ", secs, 100.0 * g_hStop[k] / n, 100.0 * g_hWalk[k] / n, 100.0 * g_hRun[k] / n, 100.0 * g_hDuck[k] / n, g_hJump[k] / secs * 60.0, g_hFlip[k] / secs * 60.0, g_hTurn[k] / secs); }
    PrintToServer("slow while roaming: air %d, walk key %d, duck %d, no input %d, weak input %d, stamina %d, hurt %d, low max %d, unexplained %d", g_hSlow[0], g_hSlow[1], g_hSlow[2], g_hSlow[3], g_hSlow[4], g_hSlow[5], g_hSlow[6], g_hSlow[7], g_hSlow[8]); for (int i = 0; i < 9; i++) g_hSlow[i] = 0;
    PrintToServer("triggers %d, while moving %.0f%%", g_hShot, g_hShot ? 100.0 * g_hShotMove / g_hShot : 0.0);
    for (int k = 0; k < 2; k++) { g_hN[k] = g_hStop[k] = g_hWalk[k] = g_hRun[k] = g_hDuck[k] = g_hJump[k] = g_hFlip[k] = 0; g_hTurn[k] = 0.0; } g_hShot = g_hShotMove = 0; return Plugin_Handled;
}

public Action Cmd_Trace(int a) { char x[8]; GetCmdArg(1, x, sizeof(x)); g_hTrace = StringToInt(x); for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && IsFakeClient(c) && IsPlayerAlive(c)) { g_hTraceC = c; break; } return Plugin_Handled; }

public Action Cmd_Admin(int a) { int h = Human(); if (h) SetUserFlagBits(h, ADMFLAG_ROOT); return Plugin_Handled; }
