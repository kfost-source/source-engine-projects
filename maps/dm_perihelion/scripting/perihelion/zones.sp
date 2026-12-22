/* Capture zones shared by Domination and Hardpoint: upright cylinders with a beam ring as the visible edge. */
#define Z_MAX 8
enum struct Zone {
    char name[32];
    float pos[3];
    float radius;
    float height;
    int owner;                 // 0, 2 or 3
    int capper;                // team making progress
    float prog;                // 0..1, capture (neutral zone) or remaining hold (owned zone)
    int nT;
    int nCT;
}
Zone g_Dom[Z_MAX], g_Hard[Z_MAX];
int g_DomN, g_HardN, g_Beam, g_Halo;
ConVar cvZoneLarge;

void Zones_Init() { RegServerCmd("ph_zones", Cmd_Zones, "Show the zones of the current mode."); cvZoneLarge = CreateConVar("ph_zone_large", "1.35", "Zone radius multiplier in the large layout.", 0, true, 1.0, true, 3.0); }
void Zones_MapStart() { g_Beam = PrecacheModel("sprites/laserbeam.vmt"); g_Halo = PrecacheModel("sprites/halo01.vmt"); }
float Zone_Radius(Zone z) { return z.radius * (g_Large ? cvZoneLarge.FloatValue : 1.0); }
bool Zone_Has(Zone z, int c)
{
    float p[3]; GetClientAbsOrigin(c, p);
    float dx = p[0] - z.pos[0], dy = p[1] - z.pos[1], r = Zone_Radius(z);
    return dx * dx + dy * dy < r * r && p[2] > z.pos[2] - 40.0 && p[2] < z.pos[2] + z.height;
}
void Zone_Count(Zone z)
{
    z.nT = z.nCT = 0;
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && IsPlayerAlive(c) && Zone_Has(z, c)) { if (GetClientTeam(c) == 2) z.nT++; else if (GetClientTeam(c) == 3) z.nCT++; }
}
void Zone_Color(int owner, bool contested, int col[4])
{
    if (contested) col = {255, 210, 40, 255};
    else if (owner == 2) col = {70, 220, 200, 255};
    else if (owner == 3) col = {255, 96, 70, 255};
    else col = {235, 235, 235, 200};
}
void Zone_Draw(Zone z, bool contested)                               // called once per second
{
    int col[4]; Zone_Color(z.owner, contested, col);
    float p[3], d = Zone_Radius(z) * 2.0; p = z.pos;
    for (int k = 0; k < 2; k++) {
        p[2] = z.pos[2] + (k == 0 ? 6.0 : 46.0);
        TE_SetupBeamRingPoint(p, d - 0.5, d, g_Beam, g_Halo, 0, 10, 1.1, k == 0 ? 7.0 : 2.5, 0.0, col, 1, 0);
        TE_SendToAll();
    }
}
