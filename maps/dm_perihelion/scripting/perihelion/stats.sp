/* Telemetry for tuning and the test report. Off by default; writes logs/ph_stats_<port>.csv when ph_stats is 1.
 * M match, S spawn, D death, F first enemy sighting, P position sample, R watchdog rescue, I idle bot, Z/H zones, X sides swapped, E end */
ConVar cvStats;
File g_StF; float g_StSpawn[MAXPLAYERS + 1]; bool g_StSaw[MAXPLAYERS + 1]; int g_StNext = 1;
void Stats_Init() { cvStats = CreateConVar("ph_stats", "0", "Write spawn, death and position telemetry to logs/ph_stats_<port>.csv."); cvStats.AddChangeHook(Stats_Changed); }
public void Stats_Changed(ConVar c, const char[] a, const char[] b)
{
    delete g_StF;
    if (cvStats.BoolValue) { char p[PLATFORM_MAX_PATH]; BuildPath(Path_SM, p, sizeof(p), "logs/ph_stats_%d.csv", FindConVar("hostport").IntValue); g_StF = OpenFile(p, "w"); }
}
void Stats_Line(const char[] f, any ...)
{
    if (g_StF == null) return;
    char x[256]; VFormat(x, sizeof(x), f, 2); g_StF.WriteLine("%.3f,%s", GetGameTime(), x);
}
void Stats_Spawn(int c, float delay, int point)
{
    if (g_StF == null) return;
    float p[3], mine[3], his[3]; GetClientAbsOrigin(c, p); GetClientMaxs(c, mine); float near = 9999.0; int over, who;
    for (int o = 1; o <= MaxClients; o++) if (o != c && IsClientInGame(o) && IsPlayerAlive(o)) {
        float q[3]; GetClientAbsOrigin(o, q); float d = GetVectorDistance(p, q);
        if (GetClientTeam(o) != GetClientTeam(c) && d < near) near = d;
        GetClientMaxs(o, his);                                        // the real height: someone ducking under a floor is shorter than 62
        if (FloatAbs(p[0] - q[0]) < 32.0 && FloatAbs(p[1] - q[1]) < 32.0 && p[2] < q[2] + his[2] && q[2] < p[2] + mine[2]) { over = 1; who = o; }
    }
    int seen = point >= 0 ? Spawns_Sight(point, GetClientTeam(c), true) : 0;
    g_StSpawn[c] = GetGameTime(); g_StSaw[c] = false;
    Stats_Line("S,%d,%d,%d,%.3f,%d,%.0f,%.0f,%.0f,%d,%.0f,%d,%d", c, IsFakeClient(c), GetClientTeam(c), delay, point, p[0], p[1], p[2], seen, near, over, who);
}
void Stats_Death(int v, int k, const char[] w, bool hs)
{
    if (g_StF == null) return;
    float a[3], b[3]; GetClientAbsOrigin(v, a); if (k > 0) GetClientAbsOrigin(k, b);
    Stats_Line("D,%d,%d,%.2f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%s,%d,%d", v, k, GetGameTime() - g_StSpawn[v], a[0], a[1], a[2], b[0], b[1], b[2], w, hs, g_StSaw[v]);
}
void Stats_Frame()                                                    // a few sight checks per tick, round robin
{
    if (g_StF == null) return;
    for (int n = 0, tr = 0; n < MaxClients && tr < 10; n++) {
        int c = g_StNext; g_StNext = g_StNext % MaxClients + 1;
        if (!IsClientInGame(c) || !IsPlayerAlive(c) || g_StSaw[c]) continue;
        float e[3], a[3], f[3]; GetClientEyePosition(c, e); GetClientEyeAngles(c, a); GetAngleVectors(a, f, NULL_VECTOR, NULL_VECTOR);
        for (int o = 1; o <= MaxClients; o++) {
            if (!IsClientInGame(o) || !IsPlayerAlive(o) || GetClientTeam(o) == GetClientTeam(c)) continue;
            float q[3], d[3]; GetClientEyePosition(o, q); SubtractVectors(q, e, d); NormalizeVector(d, d);
            if (GetVectorDotProduct(f, d) < 0.64) continue;           // 100 degrees across
            tr++; TR_TraceRayFilter(e, q, MASK_VISIBLE, RayType_EndPoint, Tr_World);
            if (!TR_DidHit()) { g_StSaw[c] = true; Stats_Line("F,%d,%.2f", c, GetGameTime() - g_StSpawn[c]); break; }
        }
    }
}
void Stats_Second()
{
    if (g_StF == null) return;
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && IsPlayerAlive(c)) { float p[3]; GetClientAbsOrigin(c, p); Stats_Line("P,%d,%d,%.0f,%.0f,%.0f,%d", c, GetClientTeam(c), p[0], p[1], p[2], IsFakeClient(c) && Bot_Attacking(c)); }
    g_StF.Flush();
}
