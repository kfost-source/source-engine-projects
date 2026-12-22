/* In-game editor for spawns and zones: ph_edit (admins). Saves to configs/perihelion/<map>.cfg. */
bool g_EdShow[MAXPLAYERS + 1];
void Editor_Init() { RegAdminCmd("ph_edit", Cmd_Edit, ADMFLAG_CONFIG, "Open the spawn and zone editor."); }
public Action Cmd_Edit(int c, int a) { if (c) { g_EdShow[c] = true; Ed_Menu(c); } return Plugin_Handled; }
void Ed_Menu(int c)
{
    int n[3]; for (int i = 0; i < g_SpN; i++) n[g_SpArea[i]]++;
    Menu m = new Menu(Menu_Ed); m.SetTitle("Editor: %d core, %d ring, %d start points\n%d domination, %d hardpoint zones", n[0], n[1], n[2], g_DomN, g_HardN);
    m.AddItem("core", "Add core spawn here"); m.AddItem("ring", "Add ring spawn here"); m.AddItem("t", "Add Lodge start here"); m.AddItem("ct", "Add Diner start here");
    m.AddItem("del", "Delete nearest spawn"); m.AddItem("dom", "Add domination zone here"); m.AddItem("hp", "Add hardpoint here");
    m.AddItem("mv", "Move nearest zone here"); m.AddItem("big", "Nearest zone: radius +10"); m.AddItem("small", "Nearest zone: radius -10"); m.AddItem("zdel", "Delete nearest zone");
    m.AddItem("save", "Save"); m.AddItem("reload", "Discard changes"); m.Display(c, MENU_TIME_FOREVER);
}
static bool Ed_Nearest(const float p[3], bool &hard, int &idx)
{
    float b = 1.0e9; idx = -1;
    for (int i = 0; i < g_DomN; i++) { float d = GetVectorDistance(p, g_Dom[i].pos); if (d < b) { b = d; idx = i; hard = false; } }
    for (int i = 0; i < g_HardN; i++) { float d = GetVectorDistance(p, g_Hard[i].pos); if (d < b) { b = d; idx = i; hard = true; } }
    return idx >= 0;
}
static void Ed_Zone(Zone z, const char[] n, const float p[3]) { strcopy(z.name, sizeof(z.name), n); z.pos = p; z.radius = 140.0; z.height = 110.0; z.owner = 0; z.prog = 0.0; }
public int Menu_Ed(Menu m, MenuAction a, int c, int k)
{
    if (a == MenuAction_End) delete m;
    if (a == MenuAction_Cancel && k == MenuCancel_Exit) g_EdShow[c] = false;
    if (a != MenuAction_Select) return 0;
    char x[8], n[32]; m.GetItem(k, x, sizeof(x)); float p[3], r[3]; GetClientAbsOrigin(c, p); GetClientEyeAngles(c, r); bool hard; int i;
    if (StrEqual(x, "core")) Spawns_Add(p, r[1], AREA_CORE, 0);
    else if (StrEqual(x, "ring")) Spawns_Add(p, r[1], AREA_RING, 0);
    else if (StrEqual(x, "t")) Spawns_Add(p, r[1], AREA_START, 2);
    else if (StrEqual(x, "ct")) Spawns_Add(p, r[1], AREA_START, 3);
    else if (StrEqual(x, "del") && g_SpN) { int b; for (i = 1; i < g_SpN; i++) if (GetVectorDistance(p, g_SpPos[i], true) < GetVectorDistance(p, g_SpPos[b], true)) b = i; Spawns_Remove(b); }
    else if (StrEqual(x, "dom") && g_DomN < Z_MAX) { Format(n, sizeof(n), "%c", 'A' + g_DomN); Ed_Zone(g_Dom[g_DomN++], n, p); }
    else if (StrEqual(x, "hp") && g_HardN < Z_MAX) { Format(n, sizeof(n), "Hardpoint %d", g_HardN + 1); Ed_Zone(g_Hard[g_HardN++], n, p); }
    else if (StrEqual(x, "mv") && Ed_Nearest(p, hard, i)) { if (hard) g_Hard[i].pos = p; else g_Dom[i].pos = p; }
    else if ((StrEqual(x, "big") || StrEqual(x, "small")) && Ed_Nearest(p, hard, i)) { float d = StrEqual(x, "big") ? 10.0 : -10.0; if (hard) g_Hard[i].radius = FloatMax(40.0, g_Hard[i].radius + d); else g_Dom[i].radius = FloatMax(40.0, g_Dom[i].radius + d); }
    else if (StrEqual(x, "zdel") && Ed_Nearest(p, hard, i)) { if (hard) { g_HardN--; for (; i < g_HardN; i++) g_Hard[i] = g_Hard[i + 1]; g_HpActive = 0; } else { g_DomN--; for (; i < g_DomN; i++) g_Dom[i] = g_Dom[i + 1]; } }
    else if (StrEqual(x, "save")) PrintToChat(c, "\x04[Perihelion]\x01 %s", Config_Save() ? "Saved." : "Could not write the config file.");
    else if (StrEqual(x, "reload")) Config_Load();
    Ed_Menu(c); return 0;
}
void Editor_Second()                                                  // markers, only for the player who is editing
{
    for (int c = 1; c <= MaxClients; c++) {
        if (!g_EdShow[c] || !IsClientInGame(c)) continue;
        float me[3]; GetClientAbsOrigin(c, me); int sent;
        for (int i = 0; i < g_SpN && sent < 24; i++) {
            if (GetVectorDistance(me, g_SpPos[i]) > 900.0) continue;
            float t[3]; t = g_SpPos[i]; t[2] += 72.0; int col[4]; Zone_Color(g_SpTeam[i], g_SpArea[i] == AREA_RING, col); sent++;
            TE_SetupBeamPoints(g_SpPos[i], t, g_Beam, 0, 0, 0, 1.1, 5.0, 5.0, 0, 0.0, col, 0); TE_SendToClient(c);
        }
        for (int i = 0; i < g_DomN; i++) Zone_Draw(g_Dom[i], false);
        for (int i = 0; i < g_HardN; i++) Zone_Draw(g_Hard[i], true);
    }
}
static void Cfg_Path(char[] p, int n, bool dir = false) { char m[64]; GetCurrentMap(m, sizeof(m)); GetMapDisplayName(m, m, sizeof(m)); BuildPath(Path_SM, p, n, dir ? "configs/perihelion" : "configs/perihelion/%s.cfg", m); }
static void Cfg_Zones(KeyValues kv, const char[] key, Zone[] z, int &n)
{
    n = 0; if (!kv.JumpToKey(key)) return;
    if (kv.GotoFirstSubKey()) {
        do {
            char s[32]; kv.GetSectionName(s, sizeof(s)); kv.GetString("name", z[n].name, sizeof(z[].name), s);
            float p[3]; kv.GetVector("pos", p); z[n].pos = p; z[n].radius = kv.GetFloat("radius", 140.0); z[n].height = kv.GetFloat("height", 110.0); z[n].owner = 0; z[n].prog = 0.0; n++;
        } while (n < Z_MAX && kv.GotoNextKey());
        kv.GoBack();
    }
    kv.GoBack();
}
static void Patrol_Add(const float p[3], int area) { if (g_PatN < PT_MAX) { g_PatPos[g_PatN] = p; g_PatArea[g_PatN] = area; g_PatVisited[g_PatN++] = 0.0; } }
void Config_Load()
{
    char p[PLATFORM_MAX_PATH]; Cfg_Path(p, sizeof(p)); g_SpN = g_DomN = g_HardN = g_PatN = 0; g_HasCore = false; g_NavClosed = 0;
    KeyValues kv = new KeyValues("perihelion");
    if (kv.ImportFromFile(p)) {
        if (kv.JumpToKey("spawns")) {
            if (kv.GotoFirstSubKey()) { do { float v[3]; char a[16]; kv.GetVector("pos", v); kv.GetString("area", a, sizeof(a)); Spawns_Add(v, kv.GetFloat("yaw"), a[0] == 'r' ? AREA_RING : a[0] == 's' ? AREA_START : AREA_CORE, kv.GetNum("team")); } while (kv.GotoNextKey()); kv.GoBack(); }
            kv.GoBack();
        }
        if ((g_HasCore = kv.JumpToKey("core"))) {
            float v[3]; kv.GetVector("mins", v); g_CoreLo[0] = v[0]; g_CoreLo[1] = v[1]; kv.GetVector("maxs", v); g_CoreHi[0] = v[0]; g_CoreHi[1] = v[1]; kv.GoBack();
        }
        if (kv.JumpToKey("patrol")) {
            if (kv.GotoFirstSubKey()) { do { float v[3]; char a[16]; kv.GetVector("pos", v); kv.GetString("area", a, sizeof(a)); Patrol_Add(v, a[0] == 'r' ? AREA_RING : AREA_CORE); } while (kv.GotoNextKey()); kv.GoBack(); }
            kv.GoBack();
        }
        Cfg_Zones(kv, "domination", g_Dom, g_DomN); Cfg_Zones(kv, "hardpoint", g_Hard, g_HardN);
    }
    delete kv;
    if (g_SpN == 0) Spawns_FromMap();
    g_PatOwn = g_PatN > 0; if (g_PatN == 0) for (int i = 0; i < g_SpN; i++) if (g_SpArea[i] != AREA_START) Patrol_Add(g_SpPos[i], g_SpArea[i]);   // no list: patrol the spawn points
    LogMessage("map config: %d spawn points, %d patrol points, %d domination zones, %d hardpoints", g_SpN, g_PatN, g_DomN, g_HardN);
}
bool Config_Save()
{
    char p[PLATFORM_MAX_PATH], s[8]; static const char A[][] = {"core", "ring", "start"};
    Cfg_Path(p, sizeof(p), true); CreateDirectory(p, 0o755); Cfg_Path(p, sizeof(p));
    KeyValues kv = new KeyValues("perihelion");
    if (g_HasCore) { float v[3]; kv.JumpToKey("core", true); v[0] = g_CoreLo[0]; v[1] = g_CoreLo[1]; kv.SetVector("mins", v); v[0] = g_CoreHi[0]; v[1] = g_CoreHi[1]; kv.SetVector("maxs", v); kv.GoBack(); }
    kv.JumpToKey("spawns", true);
    for (int i = 0; i < g_SpN; i++) { IntToString(i + 1, s, sizeof(s)); kv.JumpToKey(s, true); kv.SetVector("pos", g_SpPos[i]); kv.SetFloat("yaw", g_SpYaw[i]); kv.SetString("area", A[g_SpArea[i]]); kv.SetNum("team", g_SpTeam[i]); kv.GoBack(); }
    kv.GoBack(); kv.JumpToKey("patrol", true);
    for (int i = 0; i < g_PatN; i++) { IntToString(i + 1, s, sizeof(s)); kv.JumpToKey(s, true); kv.SetVector("pos", g_PatPos[i]); kv.SetString("area", A[g_PatArea[i]]); kv.GoBack(); }
    kv.GoBack(); kv.JumpToKey("domination", true);
    for (int i = 0; i < g_DomN; i++) { kv.JumpToKey(g_Dom[i].name, true); float v[3]; v = g_Dom[i].pos; kv.SetVector("pos", v); kv.SetFloat("radius", g_Dom[i].radius); kv.SetFloat("height", g_Dom[i].height); kv.GoBack(); }
    kv.GoBack(); kv.JumpToKey("hardpoint", true);
    for (int i = 0; i < g_HardN; i++) { IntToString(i + 1, s, sizeof(s)); kv.JumpToKey(s, true); kv.SetString("name", g_Hard[i].name); float v[3]; v = g_Hard[i].pos; kv.SetVector("pos", v); kv.SetFloat("radius", g_Hard[i].radius); kv.SetFloat("height", g_Hard[i].height); kv.GoBack(); }
    kv.GoBack(); kv.Rewind(); bool ok = kv.ExportToFile(p); delete kv; return ok;
}
