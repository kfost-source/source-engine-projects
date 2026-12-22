/* Dev only: logs every state change of joining players. */
#include <sourcemod>
#include <sdktools>
#pragma newdecls required
int g_L[65][5];
public void OnPluginStart() { HookEvent("player_team", E); HookEvent("player_spawn", E); HookEvent("player_death", E); }
public void E(Event e, const char[] n, bool b) { int c = GetClientOfUserId(e.GetInt("userid")); if (c && c < 4) LogToFileEx("phjoin.log", "J %.2f %d event %s team=%d", GetGameTime(), c, n, StrEqual(n, "player_team") ? e.GetInt("team") : -1); }
public void OnGameFrame()
{
    for (int c = 1; c < 4; c++) if (IsClientInGame(c)) {
        int v[5]; v[0] = GetClientTeam(c); v[1] = IsPlayerAlive(c); v[2] = GetEntProp(c, Prop_Send, "m_iClass"); v[3] = GetEntProp(c, Prop_Send, "m_iPlayerState"); v[4] = GetEntProp(c, Prop_Send, "m_lifeState");
        bool d; for (int i = 0; i < 5; i++) if (v[i] != g_L[c][i]) { d = true; g_L[c][i] = v[i]; }
        if (d) LogToFileEx("phjoin.log", "J %.2f %d team=%d alive=%d class=%d state=%d life=%d", GetGameTime(), c, v[0], v[1], v[2], v[3], v[4]);
    }
}
