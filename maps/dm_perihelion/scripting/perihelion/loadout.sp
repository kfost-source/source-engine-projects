/* Loadouts: chosen from a menu, remembered per player with client preferences. Bots draw a random one each life. */
static const char PRIM[][][] = { {"weapon_ak47", "AK-47"}, {"weapon_m4a1", "M4A1"}, {"weapon_galil", "Galil"}, {"weapon_famas", "FAMAS"}, {"weapon_sg552", "SG 552"}, {"weapon_aug", "AUG"},
    {"weapon_mp5navy", "MP5"}, {"weapon_p90", "P90"}, {"weapon_ump45", "UMP-45"}, {"weapon_mac10", "MAC-10"}, {"weapon_tmp", "TMP"}, {"weapon_m3", "M3 shotgun"}, {"weapon_xm1014", "XM1014 shotgun"},
    {"weapon_scout", "Scout"}, {"weapon_awp", "AWP"}, {"weapon_m249", "M249"} };
static const char SEC[][][] = { {"weapon_deagle", "Desert Eagle"}, {"weapon_usp", "USP"}, {"weapon_glock", "Glock"}, {"weapon_p228", "P228"}, {"weapon_elite", "Dual Elites"}, {"weapon_fiveseven", "Five-SeveN"} };
static const char NADE[][][] = { {"weapon_hegrenade", "HE grenade"}, {"weapon_flashbang", "Flashbang"}, {"weapon_smokegrenade", "Smoke grenade"}, {"", "None"} };
Cookie g_ckLoad[3];
int g_Load[MAXPLAYERS + 1][3]; bool g_LoadAsked[MAXPLAYERS + 1];

void Loadout_Init()
{
    g_ckLoad[0] = new Cookie("ph_primary", "Perihelion primary weapon", CookieAccess_Private);
    g_ckLoad[1] = new Cookie("ph_secondary", "Perihelion secondary weapon", CookieAccess_Private);
    g_ckLoad[2] = new Cookie("ph_grenade", "Perihelion grenade", CookieAccess_Private);
    RegConsoleCmd("sm_loadout", Cmd_Loadout, "Choose your weapons."); RegConsoleCmd("sm_guns", Cmd_Loadout, "Choose your weapons.");
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && !IsFakeClient(c) && AreClientCookiesCached(c)) OnClientCookiesCached(c);
}
public void OnClientCookiesCached(int c)
{
    static const int MAXI[] = {sizeof(PRIM), sizeof(SEC), sizeof(NADE)};
    char x[8];
    for (int k = 0; k < 3; k++) {
        g_ckLoad[k].Get(c, x, sizeof(x)); int v = StringToInt(x);
        if (x[0] && v >= 0 && v < MAXI[k]) { g_Load[c][k] = v; if (k == 0) g_LoadAsked[c] = true; }
    }
}
void Loadout_Connect(int c) { g_Load[c][0] = g_Load[c][1] = g_Load[c][2] = 0; g_LoadAsked[c] = false; }
public Action Cmd_Loadout(int c, int a) { if (c) Loadout_Menu(c, 0); return Plugin_Handled; }
void Loadout_Menu(int c, int step)
{
    Menu m = new Menu(step == 0 ? Menu_Prim : step == 1 ? Menu_Sec : Menu_Nade); char i[8];
    m.SetTitle(step == 0 ? "Loadout: primary weapon" : step == 1 ? "Loadout: sidearm" : "Loadout: grenade");
    int n = step == 0 ? sizeof(PRIM) : step == 1 ? sizeof(SEC) : sizeof(NADE);
    for (int k = 0; k < n; k++) { IntToString(k, i, sizeof(i)); m.AddItem(i, step == 0 ? PRIM[k][1] : step == 1 ? SEC[k][1] : NADE[k][1]); }
    m.Display(c, 30);
}
public int Menu_Prim(Menu m, MenuAction a, int c, int k) { return Loadout_Pick(m, a, c, k, 0); }
public int Menu_Sec(Menu m, MenuAction a, int c, int k) { return Loadout_Pick(m, a, c, k, 1); }
public int Menu_Nade(Menu m, MenuAction a, int c, int k) { return Loadout_Pick(m, a, c, k, 2); }
int Loadout_Pick(Menu m, MenuAction a, int c, int k, int step)
{
    if (a == MenuAction_End) delete m;
    if (a != MenuAction_Select) return 0;
    char x[8]; IntToString(k, x, sizeof(x)); g_Load[c][step] = k; if (AreClientCookiesCached(c)) g_ckLoad[step].Set(c, x);
    if (step < 2) Loadout_Menu(c, step + 1);
    else if (IsPlayerAlive(c) && g_ProtectUntil[c] > GetGameTime()) Loadout_Give(c);
    else PrintToChat(c, "\x04[Perihelion]\x01 New loadout from your next spawn.");
    return 0;
}
void Loadout_Give(int c)
{
    int w;
    for (int s = 0; s < 5; s++) while ((w = GetPlayerWeaponSlot(c, s)) != -1) { RemovePlayerItem(c, w); RemoveEntity(w); }
    if (IsFakeClient(c)) {                                            // rifles most often, one bot in eight with a scoped rifle
        int r = GetRandomInt(0, 99);
        int hu = Human_On(c) ? Human_Persona(c) : -1;                 // temperament shows in the choice of weapon
        if (hu == P_RUSHER && r < 60) r = 52 + r % 35; else if (hu == P_MARKSMAN && r < 55) r = 87 + r % 10; else if (hu == P_ANCHOR && r < 12) r = 97; else if (hu >= 0 && hu != P_MARKSMAN && r >= 87 && r < 97 && r % 3) r = GetRandomInt(0, 77);
        g_Load[c][0] = r < 52 ? GetRandomInt(0, 5) : r < 78 ? GetRandomInt(6, 10) : r < 87 ? GetRandomInt(11, 12) : r < 97 ? GetRandomInt(13, 14) : 15;
        g_Load[c][1] = GetRandomInt(0, sizeof(SEC) - 1); g_Load[c][2] = GetRandomInt(0, 3);
    }
    GivePlayerItem(c, "weapon_knife");
    if (NADE[g_Load[c][2]][0][0]) GivePlayerItem(c, NADE[g_Load[c][2]][0]);
    Ammo(c, GivePlayerItem(c, SEC[g_Load[c][1]][0]));
    int p = GivePlayerItem(c, PRIM[g_Load[c][0]][0]); Ammo(c, p);
    if (p > 0 && !IsFakeClient(c)) FakeClientCommand(c, "use %s", PRIM[g_Load[c][0]][0]);      // not "slot1": that opens the weapon list, which swallows the first shot
    SetEntProp(c, Prop_Send, "m_ArmorValue", 100); SetEntProp(c, Prop_Send, "m_bHasHelmet", 1);
}
static void Ammo(int c, int w)
{
    if (w <= 0 || !IsValidEntity(w)) return;
    int t = GetEntProp(w, Prop_Send, "m_iPrimaryAmmoType"), clip = GetEntProp(w, Prop_Send, "m_iClip1");
    if (t >= 0) SetEntProp(c, Prop_Send, "m_iAmmo", clip <= 10 ? 40 : clip * 4, _, t);
}
