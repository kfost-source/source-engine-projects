/* dm_perihelion arcade modes for Counter-Strike: Source. Server side only. */
#include <sourcemod>
#include <sdktools>
#include <sdkhooks>
#include <cstrike>
#pragma semicolon 1
#pragma newdecls required
#pragma dynamic 65536

public Plugin myinfo = { name = "Perihelion Arcade", author = "dm_perihelion", description = "Continuous respawn modes with killcam", version = "0.1", url = "" };

ConVar cvRespawn;
float g_RespawnAt[MAXPLAYERS + 1];
float g_DiedAt[MAXPLAYERS + 1];

#include "perihelion/killcam.sp"

public void OnPluginStart()
{
    cvRespawn = CreateConVar("ph_respawn", "3.0", "Seconds from death to respawn, for humans and bots.", 0, true, 0.5, true, 30.0);
    Killcam_Init();
    HookEvent("player_death", Ev_Death);
    HookEvent("player_spawn", Ev_Spawn);
    CreateTimer(1.0, Timer_Watchdog, _, TIMER_REPEAT);
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c)) { g_DiedAt[c] = GetGameTime(); RequestFrame(NextFrame_Model, GetClientUserId(c)); }
}
public void OnConfigsExecuted() { SetServerCvar("sv_disablefreezecam", 1); SetServerCvar("mp_holiday_nogifts", 1); }
void SetServerCvar(const char[] name, int v) { ConVar c = FindConVar(name); if (c != null) c.IntValue = v; else LogError("cvar %s does not exist in this build", name); }

/* Nobody on a team may stay dead longer than the respawn delay + 1 s, whatever went wrong. */
int g_Rescues;
public Action Timer_Watchdog(Handle t)
{
    float now = GetGameTime();
    for (int c = 1; c <= MaxClients; c++) {
        if (!IsClientInGame(c) || GetClientTeam(c) < 2 || IsPlayerAlive(c) || now - g_DiedAt[c] < cvRespawn.FloatValue + 1.0) continue;
        g_Rescues++;
        LogMessage("watchdog: respawned %L, dead for %.1f s, scheduled=%s", c, now - g_DiedAt[c], g_RespawnAt[c] > 0.0 ? "yes, but it did not take effect" : "no");
        g_RespawnAt[c] = 0.0;
        CS_RespawnPlayer(c);
    }
    return Plugin_Continue;
}
public void OnMapStart() { Killcam_MapStart(); for (int i = 0; i <= MaxClients; i++) g_RespawnAt[i] = g_DiedAt[i] = 0.0; }
public void OnMapEnd() { Killcam_StopAll(); }
public void OnPluginEnd() { Killcam_StopAll(); }
public void OnEntityCreated(int ent, const char[] cls) { if (ent > 0) Killcam_EntityCreated(ent, cls); }
public void OnEntityDestroyed(int ent) { Killcam_EntityDestroyed(ent); }
public void OnClientDisconnect(int c) { Killcam_Stop(c); g_RespawnAt[c] = 0.0; }

public void Ev_Death(Event e, const char[] n, bool nb)
{
    int v = GetClientOfUserId(e.GetInt("userid")), k = GetClientOfUserId(e.GetInt("attacker"));
    char w[32];
    e.GetString("weapon", w, sizeof(w));
    if (!v) return;
    g_DiedAt[v] = GetGameTime();
    g_RespawnAt[v] = g_DiedAt[v] + cvRespawn.FloatValue;
    Killcam_Death(v, k, w);
}
public void Ev_Spawn(Event e, const char[] n, bool nb)
{
    int c = GetClientOfUserId(e.GetInt("userid"));
    if (!c || !IsPlayerAlive(c)) return;
    Killcam_Stop(c);
    g_RespawnAt[c] = 0.0;
    RequestFrame(NextFrame_Model, GetClientUserId(c));
}
void NextFrame_Model(int uid) { int c = GetClientOfUserId(uid); if (c && IsClientInGame(c)) g_RecModel[c] = GetEntProp(c, Prop_Send, "m_nModelIndex"); }

public void OnGameFrame()
{
    Killcam_Frame();
    float now = GetGameTime();
    for (int c = 1; c <= MaxClients; c++) {
        if (g_RespawnAt[c] > 0.0 && now >= g_RespawnAt[c] - 0.001 && IsClientInGame(c) && !IsPlayerAlive(c) && GetClientTeam(c) > 1) {
            g_RespawnAt[c] = 0.0;
            CS_RespawnPlayer(c);
        }
    }
}
public Action OnPlayerRunCmd(int c, int &buttons, int &impulse, float vel[3], float ang[3], int &weapon, int &sub, int &cmd, int &tick, int &seed, int mouse[2])
{
    if (g_Kc[c].active && (buttons & IN_USE)) Killcam_Use(c);
    return Plugin_Continue;
}
