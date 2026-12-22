// Dev helper: tops up spawn entities on stock maps so 25v25 fits. Clones existing points with small offsets.
#include <sourcemod>
#include <sdktools>
#pragma semicolon 1
#pragma newdecls required
public Plugin myinfo = { name = "dev spawnfill", author = "dm_perihelion", description = "", version = "1", url = "" };
public void OnMapStart() { Fill("info_player_terrorist", 32); Fill("info_player_counterterrorist", 32); }
void Fill(const char[] cls, int want) {
    float o[64][3], a[64][3]; int n = 0, e = -1;
    while ((e = FindEntityByClassname(e, cls)) != -1 && n < 64) {
        GetEntPropVector(e, Prop_Data, "m_vecOrigin", o[n]); GetEntPropVector(e, Prop_Data, "m_angRotation", a[n]); n++;
    }
    int had = n;
    for (int i = 0; n < want && had > 0; i++, n++) {
        int s = CreateEntityByName(cls); DispatchSpawn(s);
        float p[3]; p = o[i % had]; p[2] += 1.0;
        TeleportEntity(s, p, a[i % had], NULL_VECTOR);
    }
    LogMessage("%s: %d on map, %d after fill", cls, had, n);
}
