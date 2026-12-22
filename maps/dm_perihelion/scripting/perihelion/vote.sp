/* Mode and map vote at match end. */
int g_VoteMode[3], g_VoteMap[32], g_VoteMaps; char g_VoteName[32][64]; bool g_VoteOpen;
void Vote_Start()
{
    g_VoteOpen = true; g_VoteMaps = 0; for (int i = 0; i < 3; i++) g_VoteMode[i] = 0;
    GetCurrentMap(g_VoteName[g_VoteMaps++], sizeof(g_VoteName[]));
    ArrayList L = view_as<ArrayList>(ReadMapList(_, _, "default", MAPLIST_FLAG_CLEARARRAY));
    if (L != null) { for (int i = 0; i < L.Length && g_VoteMaps < 20; i++) { char n[64]; L.GetString(i, n, sizeof(n)); if (!StrEqual(n, g_VoteName[0], false) && IsMapValid(n)) strcopy(g_VoteName[g_VoteMaps++], sizeof(g_VoteName[]), n); } delete L; }
    for (int i = 0; i < g_VoteMaps; i++) g_VoteMap[i] = 0;
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && !IsFakeClient(c)) {
        Menu m = new Menu(Menu_VoteMode); m.SetTitle("Next mode"); for (int i = 0; i < 3; i++) m.AddItem("", MODE_TITLE[i]); m.ExitButton = false; m.Display(c, 12);
    }
}
public int Menu_VoteMode(Menu m, MenuAction a, int c, int k)
{
    if (a == MenuAction_End) delete m;
    if (a != MenuAction_Select || !g_VoteOpen) return 0;
    g_VoteMode[k]++;
    Menu n = new Menu(Menu_VoteMap); n.SetTitle("Next map"); char x[80];
    for (int i = 0; i < g_VoteMaps; i++) { Format(x, sizeof(x), "%s%s", i ? "" : "Stay on ", g_VoteName[i]); n.AddItem("", x); }
    n.Display(c, 12); return 0;
}
public int Menu_VoteMap(Menu m, MenuAction a, int c, int k) { if (a == MenuAction_End) delete m; if (a == MenuAction_Select && g_VoteOpen) g_VoteMap[k]++; return 0; }
void Vote_Finish()
{
    g_VoteOpen = false; int bm = -1, bp = 0;
    for (int i = 0; i < 3; i++) if (g_VoteMode[i] > 0 && (bm < 0 || g_VoteMode[i] > g_VoteMode[bm])) bm = i;
    for (int i = 1; i < g_VoteMaps; i++) if (g_VoteMap[i] > g_VoteMap[bp]) bp = i;
    if (bm >= 0) cvMode.SetString(MODE_KEY[bm]);
    if (bp > 0) { ForceChangeLevel(g_VoteName[bp], "map vote"); return; }
    Match_Restart();
}
