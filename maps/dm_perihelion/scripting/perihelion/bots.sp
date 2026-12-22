/* Bots: count, difficulty, fill mode, objective play, and recovery of stuck or idle ones. */
ConVar cvBots, cvBotSkill, cvBotFill, cvBotObjective, cvBotIdle;
Handle g_hMoveTo, g_hHunt, g_hAttacking;
float g_BotPos[MAXPLAYERS + 1][3], g_BotStill[MAXPLAYERS + 1], g_BotNextGoal[MAXPLAYERS + 1];
bool g_PatOwn;                                                         // the map config has its own patrol list
int g_BotIdle, g_BotRelocated; ConVar g_hBotStop;
Address g_NavAreas; int g_oNavCount, g_oNavCenter, g_oNavCleared, g_NavClosed; float g_NavNext; bool g_HasCore; float g_CoreLo[2], g_CoreHi[2];     // core rectangle from the map config

void Bots_Init()
{
    cvBots = CreateConVar("ph_bots", "0", "Bots to keep on the server, 0 to 50.", 0, true, 0.0, true, 50.0);
    cvBotSkill = CreateConVar("ph_bot_difficulty", "2", "0 easy, 1 normal, 2 hard, 3 expert.", 0, true, 0.0, true, 3.0);
    cvBotFill = CreateConVar("ph_bot_fill", "0", "1: ph_bots counts everyone, so bots leave as humans join.", 0, true, 0.0, true, 1.0);
    cvBotObjective = CreateConVar("ph_bot_objective", "0.7", "Share of bots that go for the zones in objective modes.", 0, true, 0.0, true, 1.0);
    g_hBotStop = FindConVar("bot_stop");
    cvBotIdle = CreateConVar("ph_bot_idle", "4.0", "Seconds a bot may stand still out of combat before it is sent somewhere.", 0, true, 2.0);
    cvBots.AddChangeHook(Bots_Changed); cvBotSkill.AddChangeHook(Bots_Changed); cvBotFill.AddChangeHook(Bots_Changed);
    RegAdminCmd("ph_setbots", Cmd_SetBots, ADMFLAG_CONFIG, "ph_setbots <0-50> [difficulty 0-3] [fill 0|1]");
    GameData gd = new GameData("perihelion.games");
    if (gd == null) SetFailState("gamedata/perihelion.games.txt is missing");
    StartPrepSDKCall(SDKCall_Player); PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CCSBot::MoveTo");
    PrepSDKCall_AddParameter(SDKType_Vector, SDKPass_ByRef); PrepSDKCall_AddParameter(SDKType_PlainOldData, SDKPass_Plain); g_hMoveTo = EndPrepSDKCall();
    StartPrepSDKCall(SDKCall_Player); PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CCSBot::Hunt"); g_hHunt = EndPrepSDKCall();
    StartPrepSDKCall(SDKCall_Player); PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CCSBot::IsAttacking"); PrepSDKCall_SetReturnInfo(SDKType_Bool, SDKPass_Plain); g_hAttacking = EndPrepSDKCall();
    g_NavAreas = gd.GetAddress("TheNavAreas"); g_oNavCount = gd.GetOffset("NavAreas::Count"); g_oNavCenter = gd.GetOffset("CNavArea::m_center"); g_oNavCleared = gd.GetOffset("CNavArea::m_clearedTimestamp");
    Human_Init(gd); delete gd;
    if (g_hMoveTo == null || g_hHunt == null || g_hAttacking == null) LogError("bot functions not found in this build: bots will not play objectives");
}
public void Bots_Changed(ConVar c, const char[] a, const char[] b) { Bots_Apply(); }
public Action Cmd_SetBots(int c, int a)
{
    if (a < 1) { ReplyToCommand(c, "ph_setbots <0-50> [difficulty 0-3] [fill 0|1]"); return Plugin_Handled; }
    char x[8];
    if (a > 1) { GetCmdArg(2, x, sizeof(x)); cvBotSkill.IntValue = StringToInt(x); }
    if (a > 2) { GetCmdArg(3, x, sizeof(x)); cvBotFill.IntValue = StringToInt(x); }
    GetCmdArg(1, x, sizeof(x)); cvBots.IntValue = StringToInt(x); Bots_Apply();
    ReplyToCommand(c, "bots %d, difficulty %d, fill %d", cvBots.IntValue, cvBotSkill.IntValue, cvBotFill.IntValue);
    return Plugin_Handled;
}
int Humans() { int n; for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && !IsFakeClient(c) && GetClientTeam(c) > 1) n++; return n; }
void Bots_Apply()
{
    int want = cvBots.IntValue - (cvBotFill.BoolValue ? Humans() : 0);
    SetServerCvar("bot_difficulty", cvBotSkill.IntValue);
    SetServerCvar("bot_quota", want < 0 ? 0 : want);
}
/* Hunting bots walk to whichever nav area was cleared longest ago and never ask whether it is blocked, so in the small layout they would
 * all queue at the closed gates. Marking the closed areas as just cleared keeps them out of that choice. */
void Bots_CloseRing(bool closed)
{
    if (!g_HasCore || g_NavAreas == Address_Null || g_oNavCleared <= 0) return;
    int n = LoadFromAddress(g_NavAreas + view_as<Address>(g_oNavCount), NumberType_Int32), done; Address list = LoadFromAddress(g_NavAreas, NumberType_Int32);
    if (n <= 0 || n > 20000 || list == Address_Null) return;
    for (int i = 0; i < n; i++) {
        Address a = LoadFromAddress(list + view_as<Address>(i * 4), NumberType_Int32); if (a == Address_Null) continue;
        float x = view_as<float>(LoadFromAddress(a + view_as<Address>(g_oNavCenter), NumberType_Int32)), y = view_as<float>(LoadFromAddress(a + view_as<Address>(g_oNavCenter + 4), NumberType_Int32));
        if (x > g_CoreLo[0] && x < g_CoreHi[0] && y > g_CoreLo[1] && y < g_CoreHi[1]) continue;
        for (int t = 0; t < 2; t++) StoreToAddress(a + view_as<Address>(g_oNavCleared + 4 * t), closed ? view_as<int>(1.0e9) : 0, NumberType_Int32);
        done++;
    }
    g_NavClosed = closed ? done : 0; g_NavNext = GetGameTime() + 15.0;
}
bool Bot_Attacking(int c) { return g_hAttacking != null && SDKCall(g_hAttacking, c); }
void Bot_Go(int c, const float p[3]) { Human_Go(c, p); if (g_hMoveTo != null) SDKCall(g_hMoveTo, c, p, 1); }
void Bots_Spawned(int c) { GetClientAbsOrigin(c, g_BotPos[c]); g_BotStill[c] = GetGameTime(); g_BotNextGoal[c] = GetGameTime() + 0.2; Human_Spawned(c); }

/* Once per second. */
void Bots_Think()
{
    float now = GetGameTime();
    if (g_NavClosed > 0 && now >= g_NavNext) Bots_CloseRing(true);     // seeing an area over a wall resets its stamp
    for (int c = 1; c <= MaxClients; c++) {
        if (!IsClientInGame(c) || !IsFakeClient(c) || !IsPlayerAlive(c)) continue;
        float p[3]; GetClientAbsOrigin(c, p);
        if (g_State == ST_END || g_State == ST_RESTART || g_hBotStop.BoolValue) { g_BotPos[c] = p; g_BotStill[c] = now; continue; }     // frozen on purpose
        bool busy = Bot_Attacking(c);
        float dx = p[0] - g_BotPos[c][0], dy = p[1] - g_BotPos[c][1];                                  // hopping or shuffling on one spot counts as still
        if (busy || dx * dx + dy * dy > 110.0 * 110.0 || FloatAbs(p[2] - g_BotPos[c][2]) > 120.0) { g_BotPos[c] = p; g_BotStill[c] = now; }
        float still = now - g_BotStill[c];
        if (still >= 8.0) {                                           // did not react to being sent: move it
            g_BotRelocated++; int i = Spawns_Pick(c); for (int k = 0; k < 4 && i >= 0 && GetVectorDistance(g_SpPos[i], p) < 300.0; k++) i = Spawns_Pick(c);     // somewhere else, not the same corner
            LogMessage("bot %N stuck for %.1f s at %.0f %.0f %.0f, relocated", c, still, p[0], p[1], p[2]); Stats_Line("I,%d,%.1f,%.0f,%.0f,%.0f,1", c, still, p[0], p[1], p[2]);
            if (i >= 0) Spawns_Place(c, i);
            Bots_Spawned(c); continue;
        }
        if (still >= cvBotIdle.FloatValue && now >= g_BotNextGoal[c]) {
            g_BotIdle++; Stats_Line("I,%d,%.1f,%.0f,%.0f,%.0f,0", c, still, p[0], p[1], p[2]);
            Bot_Wander(c); g_BotNextGoal[c] = now + 2.0; continue;
        }
        if (g_State != ST_LIVE || busy || now < g_BotNextGoal[c]) continue;
        if (g_Mode == MODE_TDM) {                                     // patrol: always towards ground nobody has covered lately; the core first in the large layout
            if (Human_Plan(c, now)) continue;
            if (!g_PatOwn) { Bot_Seek(c); g_BotNextGoal[c] = now + GetRandomFloat(9.0, 15.0); continue; }
            Bot_Wander(c, g_Large && c % 3 != 0); g_BotNextGoal[c] = now + GetRandomFloat(4.0, 7.0); continue;
        }
        if (float(c * 37 % 100) >= cvBotObjective.FloatValue * 100.0) continue;
        float goal[3];
        if (Bot_Goal(c, goal)) { Bot_Go(c, goal); g_BotNextGoal[c] = now + GetRandomFloat(2.5, 4.5); }
    }
}
/* A map without a patrol list: spawn points sit in the two bases, so bots would only circle their own. Head for roughly where some enemy is. */
static void Bot_Seek(int c)
{
    int n, pick, team = GetClientTeam(c); float q[3];
    for (int o = 1; o <= MaxClients; o++) if (IsClientInGame(o) && IsPlayerAlive(o) && GetClientTeam(o) == 5 - team && GetRandomInt(0, n++) == 0) pick = o;
    if (!pick) { if (g_hHunt != null) SDKCall(g_hHunt, c); return; }
    GetClientAbsOrigin(pick, q); q[0] += GetRandomFloat(-250.0, 250.0); q[1] += GetRandomFloat(-250.0, 250.0); Bot_Go(c, q);
}
static void Bot_Wander(int c, bool core = false)
{
    int best = -1, team = GetClientTeam(c); float bs = 1.0e9, now = GetGameTime();
    for (int k = 0; k < 16 && g_PatN > 0; k++) {
        int i = GetRandomInt(0, g_PatN - 1);
        if (g_PatArea[i] == AREA_RING && (core || !g_Large)) continue;
        float d = GetVectorDistance(g_PatPos[i], g_BotPos[c]); if (d < 350.0) continue;
        float s = -FloatMin(now - g_PatVisited[i], 40.0) + (d > 900.0 ? (d - 900.0) * 0.04 : 0.0), near = 9999.0;
        for (int o = 1; o <= MaxClients; o++) if (IsClientInGame(o) && IsPlayerAlive(o) && GetClientTeam(o) == 5 - team) { float q[3]; GetClientAbsOrigin(o, q); q[0] -= g_PatPos[i][0]; q[1] -= g_PatPos[i][1]; near = FloatMin(near, SquareRoot(q[0] * q[0] + q[1] * q[1])); }
        if (near < 700.0) s -= 18.0;                                  // ground the enemy is close to: like following gunfire on the radar
        s += Human_Taste(c, i, g_PatPos[i]);
        if (s < bs) { bs = s; best = i; }
    }
    if (best >= 0) { g_PatVisited[best] = now; Bot_Go(c, g_PatPos[best]); }
    else if (g_hHunt != null) SDKCall(g_hHunt, c);
}
static bool Bot_Goal(int c, float out[3])
{
    int team = GetClientTeam(c), z = -1; float me[3], best = 1.0e9; GetClientAbsOrigin(c, me);
    if (g_Mode == MODE_HP) { if (g_HardN == 0) return false; z = g_HpActive; Zone_Point(g_Hard[z], out); return true; }
    for (int i = 0; i < g_DomN; i++) {
        float d = GetVectorDistance(me, g_Dom[i].pos) + float((c * 53 + i * 71) % 400);           // spreads the team over the zones
        if (g_Dom[i].owner == team && g_Dom[i].prog >= 1.0) d += 1400.0;
        if (d < best) { best = d; z = i; }
    }
    if (z < 0) return false;
    Zone_Point(g_Dom[z], out); return true;
}
static void Zone_Point(Zone z, float out[3])                          // random standing room inside a zone
{
    float r = Zone_Radius(z) * 0.75;
    for (int k = 0; k < 6; k++) {
        float a = GetRandomFloat(0.0, 6.283), d = r * SquareRoot(GetURandomFloat()), to[3];
        out[0] = z.pos[0] + Cosine(a) * d; out[1] = z.pos[1] + Sine(a) * d; out[2] = z.pos[2] + 50.0;
        to = out; to[2] -= 120.0;
        TR_TraceHullFilter(out, to, view_as<float>({-16.0, -16.0, 0.0}), view_as<float>({16.0, 16.0, 40.0}), MASK_PLAYERSOLID, Tr_World);
        if (!TR_StartSolid() && TR_DidHit()) { TR_GetEndPosition(out); return; }
    }
    out = z.pos;
}
