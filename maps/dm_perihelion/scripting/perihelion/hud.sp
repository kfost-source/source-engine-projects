/* On-screen status for humans: mode, score, time and zone state. */
Handle g_HudA, g_HudB;
void Hud_Init() { g_HudA = CreateHudSynchronizer(); g_HudB = CreateHudSynchronizer(); }
void Hud_Think()                                                      // twice a second
{
    char a[128], b[192]; int left = RoundToCeil(FloatMax(0.0, g_MatchEnd - GetGameTime()));
    if (g_State == ST_LIVE) Format(a, sizeof(a), "%s   %d:%02d\n%s %d  |  %s %d   (first to %d)", MODE_TITLE[g_Mode], left / 60, left % 60, TEAM_NAME[2], g_Score[2], TEAM_NAME[3], g_Score[3], Match_Limit());
    else if (g_State == ST_END) Format(a, sizeof(a), "%s\n%s %d  |  %s %d", g_Winner == 0 ? "Draw" : g_Winner == 2 ? "The Lodge wins" : "The Diner wins", TEAM_NAME[2], g_Score[2], TEAM_NAME[3], g_Score[3]);
    else Format(a, sizeof(a), "Waiting for players");
    if (g_State == ST_LIVE && g_Mode == MODE_DOM) {
        for (int i = 0; i < g_DomN; i++) {
            char z[48]; bool con = g_Dom[i].nT > 0 && g_Dom[i].nCT > 0; int pc = RoundToFloor(g_Dom[i].prog * 100.0);
            if (con) Format(z, sizeof(z), "%s contested", g_Dom[i].name);
            else if (g_Dom[i].owner && pc >= 100) Format(z, sizeof(z), "%s %s", g_Dom[i].name, TEAM_NAME[g_Dom[i].owner]);
            else if (g_Dom[i].owner) Format(z, sizeof(z), "%s %s %d%%", g_Dom[i].name, TEAM_NAME[g_Dom[i].owner], pc);
            else if (pc > 0) Format(z, sizeof(z), "%s taking %d%%", g_Dom[i].name, pc);
            else Format(z, sizeof(z), "%s neutral", g_Dom[i].name);
            Format(b, sizeof(b), "%s%s%s", b, i ? "   " : "", z);
        }
    } else if (g_State == ST_LIVE && g_Mode == MODE_HP && g_HardN) {
        int s = RoundToCeil(FloatMax(0.0, g_HpUntil - GetGameTime())); int t = g_Hard[g_HpActive].nT, ct = g_Hard[g_HpActive].nCT;
        Format(b, sizeof(b), "%s: %s   moves in %d s%s%s", g_Hard[g_HpActive].name, t && ct ? "contested" : t ? "held by Lodge" : ct ? "held by Diner" : "open", s, g_HpTold ? "   next: " : "", g_HpTold ? g_Hard[(g_HpActive + 1) % g_HardN].name : "");
    }
    for (int c = 1; c <= MaxClients; c++) {
        if (!IsClientInGame(c) || IsFakeClient(c) || g_Kc[c].active) continue;
        SetHudTextParams(-1.0, 0.015, 0.7, 255, 236, 200, 255, 0, 0.0, 0.0, 0.0); ShowSyncHudText(c, g_HudA, "%s", a);
        if (!b[0]) continue;
        bool ins; if (IsPlayerAlive(c)) { if (g_Mode == MODE_DOM) { for (int i = 0; i < g_DomN; i++) if (Zone_Has(g_Dom[i], c)) ins = true; } else ins = Zone_Has(g_Hard[g_HpActive], c); }
        SetHudTextParams(-1.0, 0.09, 0.7, ins ? 120 : 255, ins ? 255 : 210, ins ? 140 : 120, 255, 0, 0.0, 0.0, 0.0); ShowSyncHudText(c, g_HudB, "%s", b);
    }
}
