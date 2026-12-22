/* Hardpoint: one active zone, moving through a fixed order. */
ConVar cvHpLimit, cvHpRotate;
int g_HpActive; float g_HpUntil, g_HpNextScore; bool g_HpTold;
void Hp_Init()
{
    cvHpLimit = CreateConVar("ph_hp_limit", "250", "Points to win Hardpoint.", 0, true, 1.0);
    cvHpRotate = CreateConVar("ph_hp_rotate", "60.0", "Seconds each hardpoint stays active.", 0, true, 12.0);
}
void Hp_Start() { g_HpActive = 0; g_HpUntil = GetGameTime() + cvHpRotate.FloatValue; g_HpNextScore = GetGameTime() + 1.0; g_HpTold = false; for (int i = 0; i < g_HardN; i++) g_Hard[i].owner = 0; }
void Hp_Think()
{
    if (g_HardN == 0) return;
    float now = GetGameTime();
    if (!g_HpTold && now >= g_HpUntil - 10.0) {
        g_HpTold = true;
        PrintToChatAll("\x04[Perihelion]\x01 Next hardpoint in 10 s: \x04%s", g_Hard[(g_HpActive + 1) % g_HardN].name);
        Stats_Line("H,next,%s", g_Hard[(g_HpActive + 1) % g_HardN].name);
    }
    if (now >= g_HpUntil) {
        g_Hard[g_HpActive].owner = 0; g_HpActive = (g_HpActive + 1) % g_HardN; g_Hard[g_HpActive].owner = 0;
        g_HpUntil += cvHpRotate.FloatValue; g_HpTold = false;
        PrintToChatAll("\x04[Perihelion]\x01 Hardpoint moved: \x04%s", g_Hard[g_HpActive].name);
        Stats_Line("H,active,%s", g_Hard[g_HpActive].name);
    }
    Zone_Count(g_Hard[g_HpActive]);
    int t = g_Hard[g_HpActive].nT, ct = g_Hard[g_HpActive].nCT;
    g_Hard[g_HpActive].owner = (t > 0) == (ct > 0) ? 0 : t > 0 ? 2 : 3;
    if (now >= g_HpNextScore) { g_HpNextScore += 1.0; if (g_Hard[g_HpActive].owner) Match_Score(g_Hard[g_HpActive].owner, 1); }
}
/* Server console view of either objective mode, used by tools/modetest.py. */
public Action Cmd_Zones(int a)
{
    PrintToServer("mode %s state %d time %.2f left %.1f score %d:%d", MODE_KEY[g_Mode], g_State, GetGameTime(), g_MatchEnd - GetGameTime(), g_Score[2], g_Score[3]);
    if (g_Mode == MODE_DOM) for (int i = 0; i < g_DomN; i++) PrintToServer("zone %s owner %d capper %d prog %.3f in %d:%d radius %.0f", g_Dom[i].name, g_Dom[i].owner, g_Dom[i].capper, g_Dom[i].prog, g_Dom[i].nT, g_Dom[i].nCT, Zone_Radius(g_Dom[i]));
    if (g_Mode == MODE_HP && g_HardN) PrintToServer("active %d %s owner %d in %d:%d radius %.0f moves in %.1f", g_HpActive, g_Hard[g_HpActive].name, g_Hard[g_HpActive].owner, g_Hard[g_HpActive].nT, g_Hard[g_HpActive].nCT, Zone_Radius(g_Hard[g_HpActive]), g_HpUntil - GetGameTime());
    return Plugin_Handled;
}
