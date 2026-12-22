/* Domination: hold A, B and C. An owned zone has to be neutralised before the other team can take it. */
ConVar cvDomLimit, cvDomCap, cvDomNeutral, cvDomRate, cvDomBoost, cvDomBoostMax;
float g_DomNextScore;
void Dom_Init()
{
    cvDomLimit = CreateConVar("ph_dom_limit", "200", "Points to win Domination.", 0, true, 1.0);
    cvDomCap = CreateConVar("ph_dom_capture", "10.0", "Seconds for one player to capture a neutral zone.", 0, true, 0.5);
    cvDomNeutral = CreateConVar("ph_dom_neutralise", "6.0", "Seconds for one player to neutralise an enemy zone.", 0, true, 0.5);
    cvDomRate = CreateConVar("ph_dom_rate", "5.0", "Seconds between points for each owned zone.", 0, true, 0.5);
    cvDomBoost = CreateConVar("ph_dom_boost", "0.5", "Extra capture speed for each additional teammate.", 0, true, 0.0);
    cvDomBoostMax = CreateConVar("ph_dom_boost_max", "2.0", "Highest capture speed multiplier.", 0, true, 1.0);
}
void Dom_Start()
{
    for (int i = 0; i < g_DomN; i++) { g_Dom[i].owner = g_Dom[i].capper = 0; g_Dom[i].prog = 0.0; }
    g_DomNextScore = GetGameTime() + cvDomRate.FloatValue;
}
void Dom_Think(float dt)                                             // 10 times a second
{
    for (int i = 0; i < g_DomN; i++) {
        Zone_Count(g_Dom[i]);
        int t = g_Dom[i].nT, ct = g_Dom[i].nCT, own = g_Dom[i].owner;
        if (t > 0 && ct > 0) continue;                               // contested: paused
        int team = t > 0 ? 2 : ct > 0 ? 3 : 0, n = t + ct;
        float speed = FloatMin(1.0 + cvDomBoost.FloatValue * float(n - 1), cvDomBoostMax.FloatValue);
        if (team == 0 || team == own) {                              // drift back to the settled state
            float back = dt / cvDomCap.FloatValue * (team ? speed : 0.5);
            if (own) g_Dom[i].prog = FloatMin(1.0, g_Dom[i].prog + back);
            else g_Dom[i].prog = FloatMax(0.0, g_Dom[i].prog - back);
            continue;
        }
        if (own) {
            g_Dom[i].prog -= dt / cvDomNeutral.FloatValue * speed;
            if (g_Dom[i].prog <= 0.0) { g_Dom[i].prog = 0.0; g_Dom[i].owner = 0; g_Dom[i].capper = team; Zone_Event(g_Dom[i], team, "neutralised"); }
            continue;
        }
        if (g_Dom[i].capper != team && g_Dom[i].prog > 0.0) { g_Dom[i].prog = FloatMax(0.0, g_Dom[i].prog - dt / cvDomCap.FloatValue * speed); continue; }
        g_Dom[i].capper = team;
        g_Dom[i].prog += dt / cvDomCap.FloatValue * speed;
        if (g_Dom[i].prog >= 1.0) { g_Dom[i].prog = 1.0; g_Dom[i].owner = team; Zone_Event(g_Dom[i], team, "captured"); }
    }
    if (GetGameTime() >= g_DomNextScore) {
        g_DomNextScore += cvDomRate.FloatValue;
        int s[4]; for (int i = 0; i < g_DomN; i++) s[g_Dom[i].owner]++;
        for (int t = 2; t < 4; t++) if (s[t]) Match_Score(t, s[t]);
    }
}
void Zone_Event(Zone z, int team, const char[] what)
{
    PrintToChatAll("\x04[Perihelion]\x01 %s %s \x04%s", TEAM_NAME[team], what, z.name);
    Stats_Line("Z,%s,%d,%s", z.name, team, what);
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && !IsFakeClient(c)) ClientCommand(c, "playgamesound %s", GetClientTeam(c) == team ? "buttons/button9.wav" : "buttons/button10.wav");
}
