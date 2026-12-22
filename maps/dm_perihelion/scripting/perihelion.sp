/* dm_perihelion arcade modes for Counter-Strike: Source. Server side only.
 * This file is the core: match flow, respawning, damage rules and clean-up. Everything else is in perihelion/. */
#include <sourcemod>
#include <sdktools>
#include <sdkhooks>
#include <cstrike>
#include <clientprefs>
#pragma semicolon 1
#pragma newdecls required
#pragma dynamic 131072

public Plugin myinfo = { name = "Perihelion Arcade", author = "dm_perihelion", description = "Continuous respawn modes with killcam", version = "0.2", url = "" };

enum { MODE_TDM, MODE_DOM, MODE_HP };
enum { ST_WAIT, ST_RESTART, ST_LIVE, ST_END };
char MODE_KEY[][] = {"tdm", "dom", "hp"};
char MODE_TITLE[][] = {"Team Deathmatch", "Domination", "Hardpoint"};
char TEAM_NAME[][] = {"", "", "Lodge", "Diner"};

ConVar cvRespawn, cvProtect, cvMode, cvLayout, cvLayoutAt, cvTime, cvInter;
int g_State, g_Mode, g_Score[4], g_Winner, g_WaitN, g_Rescues, g_Matches;
bool g_Large, g_Settings;
float g_LiveAt, g_MatchEnd, g_StateAt, g_WaitAt, g_Last01, g_Next01, g_Next05, g_Next1;
float g_BotTick, g_FrOwn; int g_BotSlot;                              // whose turn it is to think, and how long our own last frame took
float g_RespawnAt[MAXPLAYERS + 1], g_DiedAt[MAXPLAYERS + 1], g_ProtectUntil[MAXPLAYERS + 1];
int g_PerfN; float g_PerfSum, g_PerfMax;
int g_FrN, g_FrLate, g_FrBad; float g_FrLast, g_FrMax, g_FrSince;   // real time between server frames

#include "perihelion/killcam.sp"
#include "perihelion/stats.sp"
#include "perihelion/spawns.sp"
#include "perihelion/zones.sp"
#include "perihelion/mode_tdm.sp"
#include "perihelion/mode_dom.sp"
#include "perihelion/mode_hardpoint.sp"
#include "perihelion/bots.sp"
#include "perihelion/human.sp"
#include "perihelion/loadout.sp"
#include "perihelion/hud.sp"
#include "perihelion/vote.sp"
#include "perihelion/editor.sp"
#include "perihelion/finale.sp"

public void OnPluginStart()
{
    cvRespawn = CreateConVar("ph_respawn", "3.0", "Seconds from death to respawn, for humans and bots.", 0, true, 0.5, true, 30.0);
    cvProtect = CreateConVar("ph_protect", "1.5", "Seconds of spawn protection. Firing ends it early.", 0, true, 0.0, true, 10.0);
    cvMode = CreateConVar("ph_mode", "tdm", "Mode for the next match: tdm, dom or hp.");
    cvLayout = CreateConVar("ph_layout", "auto", "Map layout for the next match: auto, small or large.");
    cvLayoutAt = CreateConVar("ph_layout_players", "20", "auto: use the large layout above this many players.", 0, true, 1.0);
    cvTime = CreateConVar("ph_time", "600", "Match length in seconds.", 0, true, 20.0);
    cvInter = CreateConVar("ph_intermission", "16", "Seconds between matches, with the vote and the monorail finale.", 0, true, 4.0);
    RegServerCmd("ph_kc", Cmd_Kc, "Show killcam and server state.");
    RegServerCmd("ph_perf", Cmd_Perf, "Show and reset respawn timing.");
    RegAdminCmd("ph_start", Cmd_Start, ADMFLAG_CHANGEMAP, "ph_start [tdm|dom|hp] [auto|small|large]: start a new match now.");
    RegAdminCmd("ph_end", Cmd_End, ADMFLAG_CHANGEMAP, "End the current match now.");
    Killcam_Init(); Stats_Init(); Spawns_Init(); Zones_Init(); Tdm_Init(); Dom_Init(); Hp_Init(); Bots_Init(); Loadout_Init(); Hud_Init(); Editor_Init();
    HookEvent("player_death", Ev_Death); HookEvent("player_spawn", Ev_Spawn); HookEvent("player_team", Ev_Team);
    HookEvent("round_start", Ev_Round, EventHookMode_PostNoCopy); HookEvent("weapon_fire", Ev_Fire);
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c)) { OnClientPutInServer(c); g_DiedAt[c] = GetGameTime(); RequestFrame(NextFrame_Model, GetClientUserId(c)); }
}

// ---- match flow
int Match_Limit() { return g_Mode == MODE_DOM ? cvDomLimit.IntValue : g_Mode == MODE_HP ? cvHpLimit.IntValue : g_Large ? cvTdmLimitLarge.IntValue : cvTdmLimit.IntValue; }
void Match_Score(int team, int n)
{
    if (g_State != ST_LIVE) return;
    g_Score[team] += n; SetTeamScore(team, g_Score[team]); CS_SetTeamScore(team, g_Score[team]);
    if (g_Score[team] >= Match_Limit()) Match_End();
}
float Mode_SpawnBonus(const float p[3], int team)
{
    float s;
    if (g_Mode == MODE_DOM) {
        for (int i = 0; i < g_DomN; i++) if (g_Dom[i].owner) { float d = GetVectorDistance(p, g_Dom[i].pos); if (d < 700.0) s += (g_Dom[i].owner == team ? 24.0 : -24.0) * (1.0 - d / 900.0); }
    } else if (g_Mode == MODE_HP && g_HardN) {
        float d = GetVectorDistance(p, g_Hard[g_HpActive].pos); int own = g_Hard[g_HpActive].owner;
        if (d < 350.0) s -= own == team ? 10.0 : 70.0; else if (d > 1000.0) s -= (d - 1000.0) * 0.04; else s += 14.0;
    }
    return s;
}
int TeamPlayers() { int n; for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && GetClientTeam(c) > 1) n++; return n; }
void SetState(int s) { g_State = s; g_StateAt = GetGameTime(); }
void Match_Restart()                                                  // the engine's own round restart also repairs glass, doors and shutters
{
    Bots_Even(); SetState(ST_RESTART); Killcam_StopAll(); SetServerCvar("bot_stop", 0); CS_TerminateRound(0.2, CSRoundEnd_GameStart, true);
}
public void Ev_Round(Event e, const char[] n, bool nb)
{
    static const char KILL[][] = {"func_buyzone", "func_bomb_target", "func_hostage_rescue", "hostage_entity", "weapon_c4", "info_bomb_target"};
    for (int k = 0; k < sizeof(KILL); k++) { int x = -1; while ((x = FindEntityByClassname(x, KILL[k])) != -1) RemoveEntity(x); }
    Killcam_StopAll(); Finale_Stop();
    if (g_State != ST_WAIT) Match_Begin(); else Gates_Apply();
}
void Match_Begin()
{
    char m[16]; cvMode.GetString(m, sizeof(m)); g_Mode = StrEqual(m, "dom", false) ? MODE_DOM : StrEqual(m, "hp", false) ? MODE_HP : MODE_TDM;
    if (g_Mode == MODE_DOM && g_DomN == 0 || g_Mode == MODE_HP && g_HardN == 0) { LogMessage("no zones defined for %s on this map, playing tdm", m); g_Mode = MODE_TDM; }
    cvLayout.GetString(m, sizeof(m)); int n = TeamPlayers();
    g_Large = StrEqual(m, "large", false) || (!StrEqual(m, "small", false) && n > cvLayoutAt.IntValue);      // fixed for the whole match
    Gates_Apply();
    float now = GetGameTime(); g_Score[2] = g_Score[3] = 0; g_Winner = 0; g_Matches++;
    for (int t = 2; t < 4; t++) { SetTeamScore(t, 0); CS_SetTeamScore(t, 0); g_SpStartNext[t] = 0; }
    for (int i = 0; i < SP_DEATHS; i++) g_DeadAt[i] = 0.0;
    for (int i = 0; i < g_SpN; i++) g_SpReserved[i] = 0.0;
    g_LiveAt = now; g_MatchEnd = now + cvTime.FloatValue; SetState(ST_LIVE); Sides_Reset(); Dom_Start(); Hp_Start();
    GameRules_SetProp("m_iRoundTime", cvTime.IntValue); GameRules_SetPropFloat("m_fRoundStartTime", now);    // the stock clock shows match time
    Stats_Line("M,%s,%s,%d", MODE_KEY[g_Mode], g_Large ? "large" : "small", n);
    LogMessage("match %d: %s, %s layout, %d players", g_Matches, MODE_KEY[g_Mode], g_Large ? "large" : "small", n);
    int at[MAXPLAYERS + 1]; bool placed[MAXPLAYERS + 1];
    for (int c = 1; c <= MaxClients; c++) {
        if (!IsClientInGame(c) || GetClientTeam(c) < 2) continue;
        SetEntProp(c, Prop_Data, "m_iFrags", 0); SetEntProp(c, Prop_Data, "m_iDeaths", 0);
        if (!IsPlayerAlive(c)) { g_RespawnAt[c] = now + 0.05; continue; }
        at[c] = Spawns_PickStart(c); if (at[c] >= 0) Spawns_Place(c, at[c]);
        Fresh(c); placed[c] = true;
    }
    for (int c = 1; c <= MaxClients; c++) if (placed[c]) Stats_Spawn(c, 0.0, at[c]);          // once everyone has been moved, or the log compares against old positions
}
void Match_End()
{
    if (g_State != ST_LIVE) return;
    g_Winner = g_Score[2] == g_Score[3] ? 0 : g_Score[2] > g_Score[3] ? 2 : 3;
    SetState(ST_END); Killcam_StopAll(); SetServerCvar("bot_stop", 1);
    Stats_Line("E,%d,%d,%d", g_Winner, g_Score[2], g_Score[3]); LogMessage("match over: Lodge %d, Diner %d", g_Score[2], g_Score[3]);
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && !IsFakeClient(c)) SetEntityFlags(c, GetEntityFlags(c) | FL_ATCONTROLS);
    Finale_Start(); Vote_Start();
}
void Match_Think(float now)                                           // 10 times a second
{
    switch (g_State) {
        case ST_WAIT: {                                               // start once people have stopped joining
            int n = TeamPlayers();
            if (n != g_WaitN) { g_WaitN = n; g_WaitAt = now; if (g_StateAt < 1.0) g_StateAt = now; }
            if (n > 0 && (now - g_WaitAt > 2.0 || now - g_StateAt > 15.0)) Match_Restart();
        }
        case ST_RESTART: if (now - g_StateAt > 4.0) { LogError("the engine did not restart the round, starting the match directly"); Match_Begin(); }
        case ST_LIVE: {
            if (g_Mode == MODE_DOM) Dom_Think(FloatMin(now - g_Last01, 0.25)); else if (g_Mode == MODE_HP) Hp_Think();
            if (g_State == ST_LIVE && now >= g_MatchEnd) Match_End();
        }
        case ST_END: if (now - g_StateAt > cvInter.FloatValue) { for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c)) SetEntityFlags(c, GetEntityFlags(c) & ~FL_ATCONTROLS); Vote_Finish(); }
    }
}
int FindNamed(const char[] cls, const char[] name, int from = -1)
{
    char x[64]; while ((from = FindEntityByClassname(from, cls)) != -1) { GetEntPropString(from, Prop_Data, "m_iName", x, sizeof(x)); if (StrEqual(x, name)) return from; }
    return -1;
}
void Gates_Apply()                                                    // brushes stop players, blockers tell the bots
{
    int e = -1; while ((e = FindEntityByClassname(e, "func_buyzone")) != -1) AcceptEntityInput(e, "Kill");
    e = -1; while ((e = FindNamed("logic_script", "ph_local", e)) != -1) AcceptEntityInput(e, "Kill");          // the map's own respawns are for games without this plugin
    e = -1; while ((e = FindNamed("func_brush", "ph_gate", e)) != -1) AcceptEntityInput(e, g_Large ? "Disable" : "Enable");
    e = -1; while ((e = FindNamed("func_nav_blocker", "ph_gate_nav", e)) != -1) AcceptEntityInput(e, g_Large ? "UnblockNav" : "BlockNav");
    Bots_CloseRing(!g_Large);
}
public Action Cmd_Start(int c, int a) { char x[16]; if (a > 0) { GetCmdArg(1, x, sizeof(x)); cvMode.SetString(x); } if (a > 1) { GetCmdArg(2, x, sizeof(x)); cvLayout.SetString(x); } Match_Restart(); return Plugin_Handled; }
public Action Cmd_End(int c, int a) { Match_End(); return Plugin_Handled; }

// ---- server set-up
void SetServerCvar(const char[] name, int v) { ConVar c = FindConVar(name); if (c == null) { LogError("cvar %s does not exist in this build", name); return; } if (c.IntValue != v) c.IntValue = v; }
public void OnConfigsExecuted()
{
    static const char C[][] = {"mp_ignore_round_win_conditions", "mp_freezetime", "mp_roundtime", "mp_autoteambalance", "mp_limitteams", "mp_friendlyfire", "mp_autokick", "mp_timelimit", "mp_winlimit", "mp_maxrounds",
        "mp_spawnprotectiontime", "mp_holiday_nogifts", "sv_disablefreezecam", "bot_join_after_player", "bot_auto_vacate", "bot_defer_to_human", "bot_allow_rogues"};
    static const int V[] = {1, 0, 9, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0};
    for (int i = 0; i < sizeof(C); i++) SetServerCvar(C[i], V[i]);
    FindConVar("bot_quota_mode").SetString("normal"); FindConVar("bot_join_team").SetString("any"); FindConVar("bot_chatter").SetString("off");
    // Once per plugin load, not once per map: a voted mode or an admin's bot count must survive a map change.
    if (!g_Settings) { g_Settings = true; ServerCommand("exec perihelion.cfg"); ServerExecute(); }
    Bots_Apply();
}
public void OnMapStart()
{
    Killcam_MapStart(); Finale_MapStart(); Zones_MapStart(); Config_Load();
    PrecacheSound("buttons/button9.wav"); PrecacheSound("buttons/button10.wav");
    for (int i = 0; i <= MaxClients; i++) g_RespawnAt[i] = g_DiedAt[i] = g_ProtectUntil[i] = 0.0;
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && GetClientTeam(c) > 1 && !IsPlayerAlive(c)) { g_DiedAt[c] = GetGameTime(); g_RespawnAt[c] = g_DiedAt[c] + 1.0; }     // the plugin was loaded in mid-match
    g_LiveAt = 0.0; g_State = ST_WAIT; g_StateAt = g_WaitAt = 0.0; g_WaitN = 0; g_Large = false; g_Last01 = g_Next01 = g_Next05 = g_Next1 = g_BotTick = 0.0;
}
public void OnMapEnd() { Killcam_StopAll(); }
public void OnPluginEnd() { Killcam_StopAll(); Finale_Stop(); SetServerCvar("bot_stop", 0); }
public void OnEntityCreated(int ent, const char[] cls) { if (ent > 0) Killcam_EntityCreated(ent, cls); }
public void OnEntityDestroyed(int ent) { Killcam_EntityDestroyed(ent); }
public void OnClientPutInServer(int c)
{
    g_Form[c] = 0.0; Human_Leave(c); SDKHook(c, SDKHook_OnTakeDamage, Hook_Damage); SDKHook(c, SDKHook_WeaponDropPost, Hook_Drop);
    if (!IsFakeClient(c) && !AreClientCookiesCached(c)) Loadout_Connect(c);
    g_RespawnAt[c] = g_ProtectUntil[c] = 0.0; g_EdShow[c] = false;
}
public void OnClientDisconnect(int c) { Killcam_Stop(c); g_RespawnAt[c] = g_ProtectUntil[c] = 0.0; if (!IsFakeClient(c) && cvBotFill.BoolValue) RequestFrame(NextFrame_Bots); }
void NextFrame_Bots(any x) { Bots_Apply(); }

// ---- damage, protection, clean-up
public Action Hook_Damage(int v, int &att, int &inf, float &dmg, int &type)
{
    if (g_State == ST_END || GetGameTime() < g_ProtectUntil[v]) return Plugin_Handled;
    return Plugin_Continue;
}
void Protect(int c, float secs)
{
    g_ProtectUntil[c] = secs > 0.0 ? GetGameTime() + secs : 0.0;
    SetEntityRenderColor(c, 255, secs > 0.0 ? 214 : 255, secs > 0.0 ? 110 : 255, 255);
}
public void Ev_Fire(Event e, const char[] n, bool nb) { int c = GetClientOfUserId(e.GetInt("userid")); if (!c) return; if (g_ProtectUntil[c] > 0.0) Protect(c, 0.0); if (IsPlayerAlive(c)) Human_Fire(c); }
float CleanDelay() { return FloatMax(3.0, 11.0 - 0.2 * float(TeamPlayers())); }     // 8.6 s at 12 players, 3 s from 40
public void Hook_Drop(int c, int w) { if (w > MaxClients && IsValidEntity(w)) CreateTimer(CleanDelay(), Timer_Weapon, EntIndexToEntRef(w), TIMER_FLAG_NO_MAPCHANGE); }
public Action Timer_Weapon(Handle t, int ref) { int w = EntRefToEntIndex(ref); if (w > 0 && GetEntPropEnt(w, Prop_Send, "m_hOwnerEntity") == -1) RemoveEntity(w); return Plugin_Stop; }
public Action Timer_Ragdoll(Handle t, int ref) { int r = EntRefToEntIndex(ref); if (r > 0) RemoveEntity(r); return Plugin_Stop; }
void NextFrame_Ragdoll(int uid)
{
    int c = GetClientOfUserId(uid); if (!c || !IsClientInGame(c)) return;
    int r = GetEntPropEnt(c, Prop_Send, "m_hRagdoll"); if (r > 0) CreateTimer(FloatMax(CleanDelay(), cvRespawn.FloatValue + 0.3), Timer_Ragdoll, EntIndexToEntRef(r), TIMER_FLAG_NO_MAPCHANGE);
}
public Action CS_OnBuyCommand(int c, const char[] w) { return Plugin_Handled; }

// ---- death and respawn
public void Ev_Death(Event e, const char[] n, bool nb)
{
    int v = GetClientOfUserId(e.GetInt("userid")), k = GetClientOfUserId(e.GetInt("attacker"));
    char w[32]; e.GetString("weapon", w, sizeof(w));
    if (!v) return;
    g_DiedAt[v] = GetGameTime(); g_RespawnAt[v] = g_DiedAt[v] + cvRespawn.FloatValue;
    Stats_Death(v, k, w, e.GetBool("headshot")); Spawns_Death(v); if (IsFakeClient(v)) Human_Died(v, k);
    RequestFrame(NextFrame_Ragdoll, e.GetInt("userid"));
    if (g_State != ST_LIVE) return;
    Killcam_Death(v, k, w);
    if (g_Mode == MODE_TDM) Tdm_Kill(v, k);
}
/* Joining a team fires no death event, so the first spawn is scheduled here. A real death afterwards overrides it. */
public void Ev_Team(Event e, const char[] n, bool nb)
{
    int c = GetClientOfUserId(e.GetInt("userid"));
    if (!c || e.GetBool("disconnect")) return;
    g_DiedAt[c] = GetGameTime(); g_RespawnAt[c] = e.GetInt("team") > 1 ? g_DiedAt[c] + 0.5 : 0.0;
    if (!IsFakeClient(c) && cvBotFill.BoolValue) RequestFrame(NextFrame_Bots);
}
bool ReadyToSpawn(int c) { return GetEntProp(c, Prop_Send, "m_iClass") != 0; }   // no class yet: a human is in the menu, or a bot is one think behind
public void Ev_Spawn(Event e, const char[] n, bool nb)
{
    int c = GetClientOfUserId(e.GetInt("userid"));
    if (!c || !IsPlayerAlive(c)) return;
    // the respawn schedule stays: a late joiner gets this event and is then dropped into observer mode in the same frame
    Killcam_Stop(c); RequestFrame(NextFrame_Spawned, GetClientUserId(c));
}
void NextFrame_Spawned(int uid) { int c = GetClientOfUserId(uid); if (c && IsClientInGame(c) && IsPlayerAlive(c)) { NextFrame_Model(uid); Loadout_Give(c); if (!IsFakeClient(c) && !g_LoadAsked[c]) { g_LoadAsked[c] = true; Loadout_Menu(c, 0); } } }
void NextFrame_Model(int uid) { int c = GetClientOfUserId(uid); if (c && IsClientInGame(c)) g_RecModel[c] = GetEntProp(c, Prop_Send, "m_nModelIndex"); }
void Fresh(int c) { Protect(c, cvProtect.FloatValue); SetEntProp(c, Prop_Send, "m_iAccount", 0); if (IsFakeClient(c)) Bots_Spawned(c); }
void Respawn(int c)
{
    float now = GetGameTime(), t0 = GetEngineTime();
    int i = g_State == ST_LIVE && now - g_StateAt > 3.0 ? Spawns_Pick(c) : Spawns_PickStart(c);
    if (i < 0) i = Spawns_Pick(c);
    CS_RespawnPlayer(c);
    if (!IsPlayerAlive(c)) { g_RespawnAt[c] = now + 0.1; return; }    // refused: keep trying, the watchdog is only a backstop
    g_RespawnAt[c] = 0.0;
    if (i >= 0) Spawns_Place(c, i);
    Fresh(c); Stats_Spawn(c, now - g_DiedAt[c], i);
    float ms = (GetEngineTime() - t0) * 1000.0; g_PerfN++; g_PerfSum += ms; if (ms > g_PerfMax) g_PerfMax = ms;
}
/* Nobody on a team may stay dead longer than the respawn delay + 1 s, whatever went wrong. */
void Watchdog(float now)
{
    if (g_State == ST_END || g_State == ST_RESTART) return;
    for (int c = 1; c <= MaxClients; c++) {
        if (!IsClientInGame(c) || GetClientTeam(c) < 2 || IsPlayerAlive(c) || !ReadyToSpawn(c) || now - g_DiedAt[c] < cvRespawn.FloatValue + 1.0) continue;
        g_Rescues++; Stats_Line("R,%d,%.2f", c, now - g_DiedAt[c]);
        LogMessage("watchdog: respawned %L, dead for %.1f s, scheduled=%s", c, now - g_DiedAt[c], g_RespawnAt[c] > 0.0 ? "yes, but it did not take effect" : "no");
        Respawn(c);
    }
}
public void OnGameFrame()
{
    float et = GetEngineTime(), gap = (et - g_FrLast) * 1000.0; g_FrLast = et;
    if (gap > 30.0) Stats_Line("G,%.1f,%.1f,%d", gap, g_FrOwn, g_State);
    if (g_FrN++ > 0) { if (gap > 22.0) g_FrLate++; if (gap > 50.0) g_FrBad++; if (gap > g_FrMax) g_FrMax = gap; } else g_FrSince = et;
    if (cvKcOn.BoolValue) Killcam_Frame();
    float now = GetGameTime();
    for (int c = 1; c <= MaxClients; c++) {
        if (g_ProtectUntil[c] > 0.0 && now >= g_ProtectUntil[c] && IsClientInGame(c)) Protect(c, 0.0);
        if (g_RespawnAt[c] <= 0.0 || now < g_RespawnAt[c] - 0.001 || !IsClientInGame(c)) continue;
        if (IsPlayerAlive(c)) g_RespawnAt[c] = 0.0;
        else if (GetClientTeam(c) > 1 && g_State != ST_END && g_State != ST_RESTART && ReadyToSpawn(c)) Respawn(c);
    }
    if (now >= g_BotTick) { g_BotTick = now + 0.0149; g_BotSlot = g_BotSlot % 66 + 1; if (g_BotSlot <= MaxClients) Bots_Think(g_BotSlot, now); }          // one bot per tick, each once a second
    Stats_Frame(); Finale_Frame();
    if (now >= g_Next01) { g_Next01 = now + 0.0999; Match_Think(now); g_Last01 = now; }     // real elapsed time: a step is 7 ticks, not exactly 0.1 s
    if (now >= g_Next05) { g_Next05 = now + 0.5; Hud_Think(); }
    if (now >= g_Next1) {
        g_Next1 = now + 1.0; Watchdog(now); if (g_State == ST_LIVE) Sides_Think(now); Bots_Second(now); Stats_Second(); Editor_Second();
        if (g_State == ST_LIVE && g_Mode == MODE_DOM) { for (int i = 0; i < g_DomN; i++) Zone_Draw(g_Dom[i], g_Dom[i].nT > 0 && g_Dom[i].nCT > 0); }
        else if (g_State == ST_LIVE && g_Mode == MODE_HP && g_HardN) Zone_Draw(g_Hard[g_HpActive], g_Hard[g_HpActive].nT > 0 && g_Hard[g_HpActive].nCT > 0);
    }
    g_FrOwn = (GetEngineTime() - et) * 1000.0;
}
public Action OnPlayerRunCmd(int c, int &buttons, int &impulse, float vel[3], float ang[3], int &weapon, int &sub, int &cmd, int &tick, int &seed, int mouse[2])
{
    if (IsFakeClient(c)) return IsPlayerAlive(c) && Human_Cmd(c, buttons, vel, ang) ? Plugin_Changed : Plugin_Continue;
    if (g_Kc[c].active && (buttons & IN_USE)) Killcam_Use(c);
    return Plugin_Continue;
}

// ---- diagnostics
public Action Cmd_Kc(int a)
{
    int g, made, seen, views, t[4], alive;
    for (int i = 0; i < KC_MAXGHOSTS; i++) { if (g_GhostViewer[i]) g++; if (EntRefToEntIndex(g_GhostEnt[i]) != INVALID_ENT_REFERENCE) made++; }
    for (int c = 1; c <= MaxClients; c++) { seen += g_KcSeen[c]; if (g_Kc[c].active) views++; if (IsClientInGame(c)) { t[GetClientTeam(c)]++; if (IsPlayerAlive(c)) alive++; } }
    PrintToServer("killcams running %d (counter %d), ghosts in use %d, pooled %d, killcams served %d, watchdog rescues %d, edicts %d", views, g_KcActive, g, made, seen, g_Rescues, GetEntityCount());
    PrintToServer("state %d mode %s layout %s score %d:%d, teams %d v %d (%d alive), spawns %d (in view %d, fallback %d), idle %d, walked clear %d, relocated %d, closed nav areas %d, settings %d, bots fell back %d, looked at shots %d, held %d, went along %d, chased %d, circled %d, kept the angle %d", g_State, MODE_KEY[g_Mode], g_Large ? "large" : "small", g_Score[2], g_Score[3], t[2], t[3], alive, g_SpPicks, g_SpInView, g_SpFallback, g_BotIdle, g_BotFreed, g_BotRelocated, g_NavClosed, g_Settings, g_HuCount[0], g_HuCount[1], g_HuCount[2], g_HuCount[3], g_HuCount[4], g_HuCount[5], g_HuCount[6]);
    return Plugin_Handled;
}
public Action Cmd_Perf(int a)
{
    PrintToServer("respawns %d, mean %.2f ms, max %.2f ms", g_PerfN, g_PerfN ? g_PerfSum / g_PerfN : 0.0, g_PerfMax); g_PerfN = 0; g_PerfSum = g_PerfMax = 0.0;
    float secs = GetEngineTime() - g_FrSince;
    PrintToServer("frames %d in %.1f s = %.2f per second, gaps over 22 ms: %d, over 50 ms: %d, longest %.1f ms", g_FrN, secs, float(g_FrN) / FloatMax(0.01, secs), g_FrLate, g_FrBad, g_FrMax);
    g_FrN = g_FrLate = g_FrBad = 0; g_FrMax = 0.0;
    return Plugin_Handled;
}
