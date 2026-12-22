/* End of match: the fallen monorail powers up, rights itself, sweeps the plaza with its lights and pulls away.
 * Works on any map that has the brushes ph_car_fallen and ph_car_moving and the targets ph_car_rest, ph_car_rail
 * and ph_finale_cam; other maps simply have no finale. Humans watch it through one shared camera. */
int g_FinCar = INVALID_ENT_REFERENCE, g_FinFallen = INVALID_ENT_REFERENCE, g_FinCam = INVALID_ENT_REFERENCE;
int g_FinStep; float g_FinAt, g_FinRest[3], g_FinRestA[3], g_FinRail[3], g_FinRailA[3], g_FinEye[3];
#define FIN_LEN 15.0
static const char FIN_SND[][] = {"ambient/energy/spark1.wav", "ambient/energy/spark4.wav", "ambient/machines/thumper_startup1.wav", "ambient/machines/train_horn_2.wav", "ambient/machines/train_pass_2.wav"};

void Finale_MapStart() { for (int i = 0; i < sizeof(FIN_SND); i++) PrecacheSound(FIN_SND[i]); g_FinAt = 0.0; }
static bool Target(const char[] name, float p[3], float a[3])
{
    int e = FindNamed("info_target", name); if (e == -1) return false;
    GetEntPropVector(e, Prop_Data, "m_vecOrigin", p); GetEntPropVector(e, Prop_Data, "m_angRotation", a); return true;
}
void Finale_Start()
{
    float x[3]; int f = FindNamed("func_brush", "ph_car_fallen"), m = FindNamed("func_brush", "ph_car_moving");
    if (f == -1 || m == -1 || !Target("ph_car_rest", g_FinRest, g_FinRestA) || !Target("ph_car_rail", g_FinRail, g_FinRailA)) return;
    g_FinFallen = EntIndexToEntRef(f); g_FinCar = EntIndexToEntRef(m); g_FinAt = GetGameTime(); g_FinStep = 0;
    if (!Target("ph_finale_cam", g_FinEye, x)) return;
    int cam = CreateEntityByName("prop_dynamic_override"); if (cam == -1) return;
    DispatchKeyValue(cam, "model", "models/weapons/w_bullet.mdl"); DispatchKeyValue(cam, "solid", "0"); DispatchSpawn(cam);
    SetEntityRenderMode(cam, RENDER_NONE); SetEdictFlags(cam, GetEdictFlags(cam) | FL_EDICT_ALWAYS); SetEntProp(cam, Prop_Send, "m_nSolidType", 0);
    g_FinCam = EntIndexToEntRef(cam); Finale_Aim(cam, g_FinRest);
    for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && !IsFakeClient(c)) SetClientViewEntity(c, cam);
}
static void Finale_Aim(int cam, const float at[3])
{
    float d[3], a[3], t[3]; t = at; t[2] += 50.0; SubtractVectors(t, g_FinEye, d); GetVectorAngles(d, a);
    if (a[0] > 180.0) a[0] -= 360.0;
    TeleportEntity(cam, g_FinEye, a, NULL_VECTOR);
}
static float Ease(float t) { t = t < 0.0 ? 0.0 : t > 1.0 ? 1.0 : t; return t * t * (3.0 - 2.0 * t); }
static void Say(int car, int i, int pitch = 100) { EmitSoundToAll(FIN_SND[i], car, SNDCHAN_AUTO, SNDLEVEL_GUNFIRE, SND_NOFLAGS, 1.0, pitch); }
void Finale_Frame()
{
    if (g_FinAt <= 0.0) return;
    int f = EntRefToEntIndex(g_FinFallen), m = EntRefToEntIndex(g_FinCar), cam = EntRefToEntIndex(g_FinCam);
    if (f <= 0 || m <= 0) { Finale_Stop(); return; }
    float speed = FloatMax(1.0, FIN_LEN / FloatMax(3.0, cvInter.FloatValue - 0.5)), t = (GetGameTime() - g_FinAt) * speed, p[3], a[3];
    if (g_FinStep == 0) { Say(f, 0); g_FinStep = 1; }
    if (g_FinStep == 1 && t > 0.7) { Say(f, 1, 90); g_FinStep = 2; }
    if (g_FinStep == 2 && t > 1.3) {
        AcceptEntityInput(f, "Disable"); TeleportEntity(m, g_FinRest, g_FinRestA, NULL_VECTOR); AcceptEntityInput(m, "Enable"); Say(m, 2);
        int r = FindNamed("logic_relay", "ph_finale"); if (r != -1) AcceptEntityInput(r, "Trigger");
        g_FinStep = 3;
    }
    if (g_FinStep < 3) return;
    float up = Ease((t - 1.8) / 4.0), wob = up > 0.0 && t < 10.0 ? Sine(t * 5.0) * 1.6 * (1.0 - Ease((t - 1.8) / 6.0)) : 0.0;
    float scan = Ease((t - 5.6) / 0.6) * (1.0 - Ease((t - 9.0) / 0.8));                                          // hover and look around the plaza
    for (int i = 0; i < 3; i++) { p[i] = g_FinRest[i] + (g_FinRail[i] - g_FinRest[i]) * up; a[i] = g_FinRestA[i] + (g_FinRailA[i] - g_FinRestA[i]) * up; }
    a[0] += 9.0 * scan; a[1] += 34.0 * scan * Sine((t - 5.8) * 1.9); a[2] += wob;
    if (g_FinStep == 3 && t > 9.4) { Say(m, 3); g_FinStep = 4; }
    if (t > 9.8) {
        if (g_FinStep == 4) { Say(m, 4); g_FinStep = 5; }
        float d = 0.5 * 175.0 * (t - 9.8) * (t - 9.8), v[3]; GetAngleVectors(g_FinRailA, v, NULL_VECTOR, NULL_VECTOR); ScaleVector(v, d); AddVectors(p, v, p);
    }
    TeleportEntity(m, p, a, NULL_VECTOR);
    if (cam > 0) Finale_Aim(cam, p);
    if (t >= FIN_LEN) { AcceptEntityInput(m, "Disable"); g_FinAt = 0.0; }                                            // gone into the tunnel; the camera stays until the next match
}
void Finale_Stop()                                                    // put everything back for the next match
{
    int f = EntRefToEntIndex(g_FinFallen), m = EntRefToEntIndex(g_FinCar), cam = EntRefToEntIndex(g_FinCam);
    if (m > 0) AcceptEntityInput(m, "Disable");
    if (f > 0) AcceptEntityInput(f, "Enable");
    if (cam > 0) { for (int c = 1; c <= MaxClients; c++) if (IsClientInGame(c) && !IsFakeClient(c)) SetClientViewEntity(c, c); RemoveEntity(cam); }
    g_FinAt = 0.0; g_FinCar = g_FinFallen = g_FinCam = INVALID_ENT_REFERENCE;
}
