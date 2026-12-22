/* Killcam: true first-person replay for human victims.
 *
 * Every tick the server state of each living player goes into a ring buffer: position, eye angles, FOV, view model
 * and the real animation state (base sequence, pose parameters, overlay layers). On death the victim's view entity
 * becomes a camera that follows the killer's recorded eye path, 2.5 s in the past and in real time. Players near that
 * view are shown as pooled ghosts which only the victim receives. Shots are replayed by resending the original
 * fire-bullets temp entity, so tracers, impacts and spread are the ones that really happened.
 *
 * Playback runs exactly KC_LEAD seconds behind the live game, so frames are read straight from the ring; nothing is copied.
 */
#define REC_TICKS   384            // 5.7 s at 66.67 ticks/s
#define REC_LAYERS  6
#define KC_MAXGHOSTS 48            // compile-time pool bound, the live cap is ph_killcam_ghosts
#define KC_MAXSHOTS 2048
#define KC_MAXSNDS  1024

enum {
    RF_FLAGS = 0, RF_X, RF_Y, RF_Z, RF_PITCH, RF_YAW, RF_BODYYAW, RF_VIEWZ, RF_SEQ, RF_CYCLE, RF_POSE0, RF_POSE1, RF_POSE2,
    RF_FOV, RF_WMODEL, RF_HEALTH, RF_VMODEL, RF_VSEQ, RF_NLAY, RF_LAY, RF_SIZE = RF_LAY + REC_LAYERS * 3
};
#define RFL_ALIVE  1
#define RFL_VMHIDE 2               // no view model on screen (scoped in)

int g_Rec[REC_TICKS * (MAXPLAYERS + 1) * RF_SIZE];
int g_RecModel[MAXPLAYERS + 1];                       // player model index, stable for one life
int g_RecTick;                                        // absolute tick of the newest frame

// ---- recorded shots and sounds
enum struct Shot {
    int tick;
    int player;
    float org[3];
    float pitch;
    float yaw;
    int weapon;
    int mode;
    int seed;
    float inacc;
    float spread;
}
Shot g_Shots[KC_MAXSHOTS];
int g_ShotHead;
int g_SndTick[KC_MAXSNDS], g_SndEnt[KC_MAXSNDS], g_SndChan[KC_MAXSNDS], g_SndLevel[KC_MAXSNDS], g_SndPitch[KC_MAXSNDS], g_SndHead;
float g_SndVol[KC_MAXSNDS], g_SndPos[KC_MAXSNDS][3];
char g_SndName[KC_MAXSNDS][96];

#define KC_MAXBOOM 32
int g_BoomTick[KC_MAXBOOM], g_BoomHead, g_BoomInt[KC_MAXBOOM][6];
float g_BoomPos[KC_MAXBOOM][3], g_BoomNrm[KC_MAXBOOM][3], g_BoomScale[KC_MAXBOOM];

// ---- per viewer playback
enum struct KcView {
    bool active;
    bool pending;                  // death seen, playback starts next frame
    int killer;
    int killerUid;
    int killTick;                  // recorded tick of the death
    int firstTick;
    int startedAt;                 // live tick on which playback began
    int cam;                       // entity reference
    int gun;                       // first-person weapon model riding on the camera
    int gunModel;
    bool gunReset;
    int shotCursor;
    int sndCursor;
    int boomCursor;
    int lastVSeq;
    int lastFov;
    bool killShown;
    bool grenade;                  // killer was already dead, or the kill came from a grenade
    int nade;                      // slot in the projectile track, -1 if none
    char weapon[32];
    int killerHp;
}
KcView g_Kc[MAXPLAYERS + 1];
bool g_KcReplaying;                // set while we send recorded effects ourselves
int g_KcActive;                    // number of running playbacks
int g_KcSeen[MAXPLAYERS + 1];      // playbacks served, for the test report

// ---- ghost pool
int g_GhostEnt[KC_MAXGHOSTS], g_GhostGun[KC_MAXGHOSTS], g_GhostViewer[KC_MAXGHOSTS], g_GhostOf[KC_MAXGHOSTS], g_GhostModel[KC_MAXGHOSTS], g_GhostGunModel[KC_MAXGHOSTS];
bool g_GhostShown[KC_MAXGHOSTS];
int g_EntViewer[2049];             // entity index -> the only client that may receive it (0 = not ours)

Handle g_hSetNumOverlays;
int g_offOverlay = -1, g_LayerStride;
int oOrigin, oEye, oRot, oViewZ, oSeq, oCycle, oPose, oFov, oActive, oVm, oHealth, oWorldModel, oVmModel, oVmSeq, oVmParity;
ConVar cvKcBotTest, cvKcGunX, cvKcGunZ, cvKcGunSize, cvKcOn, cvKcLead, cvKcGhosts, cvKcPerView, cvKcTail;
Handle g_KcHud;

void Killcam_Init()
{
    cvKcOn = CreateConVar("ph_killcam", "1", "Show killcams to human players.", 0, true, 0.0, true, 1.0);
    cvKcLead = CreateConVar("ph_killcam_lead", "2.5", "Seconds of play before the kill that a killcam shows.", 0, true, 0.5, true, 2.8);
    cvKcTail = CreateConVar("ph_killcam_tail", "0.8", "Most seconds a killcam holds the final view after the kill. A respawn always ends it.", 0, true, 0.0, true, 2.0);
    cvKcGhosts = CreateConVar("ph_killcam_ghosts", "28", "Most ghost players that may exist at once, over all killcams.", 0, true, 1.0, true, float(KC_MAXGHOSTS));
    cvKcPerView = CreateConVar("ph_killcam_ghosts_per_view", "7", "Most ghost players in one killcam.", 0, true, 1.0, true, 16.0);
    cvKcBotTest = CreateConVar("ph_killcam_bot_test", "0", "Test only: also run killcams for bots in client slots up to this number.", FCVAR_DONTRECORD, true, 0.0, true, float(MAXPLAYERS));
    cvKcGunX = CreateConVar("ph_killcam_gun_x", "-13.0", "Forward offset of the first-person weapon in a killcam.");
    cvKcGunSize = CreateConVar("ph_killcam_gun_size", "2.5", "The first-person weapon in a killcam is this much larger and further away. It looks the same, but the near edge of the view no longer cuts into it.", 0, true, 1.0, true, 6.0);
    cvKcGunZ = CreateConVar("ph_killcam_gun_z", "-1.0", "Vertical offset of the first-person weapon in a killcam.");
    g_KcHud = CreateHudSynchronizer();

    GameData gd = new GameData("perihelion.games");
    if (gd != null) {
        StartPrepSDKCall(SDKCall_Entity);
        if (PrepSDKCall_SetFromConf(gd, SDKConf_Signature, "CBaseAnimatingOverlay::SetNumAnimOverlays")) {
            PrepSDKCall_AddParameter(SDKType_PlainOldData, SDKPass_Plain);
            g_hSetNumOverlays = EndPrepSDKCall();
        }
        delete gd;
    }
    if (g_hSetNumOverlays == null) LogError("SetNumAnimOverlays not found: killcam ghosts will lack upper-body animation");

    oOrigin = FindSendPropInfo("CBaseEntity", "m_vecOrigin");
    oRot = FindSendPropInfo("CBaseEntity", "m_angRotation");
    oEye = FindSendPropInfo("CCSPlayer", "m_angEyeAngles[0]");
    oViewZ = FindSendPropInfo("CBasePlayer", "m_vecViewOffset[2]");
    oSeq = FindSendPropInfo("CBaseAnimating", "m_nSequence");
    oCycle = FindSendPropInfo("CBaseAnimating", "m_flCycle");
    oPose = FindSendPropInfo("CBaseAnimating", "m_flPoseParameter");
    oFov = FindSendPropInfo("CBasePlayer", "m_iFOV");
    oActive = FindSendPropInfo("CBasePlayer", "m_hActiveWeapon");
    oHealth = FindSendPropInfo("CBasePlayer", "m_iHealth");
    oWorldModel = FindSendPropInfo("CBaseCombatWeapon", "m_iWorldModelIndex");
    oVmModel = FindSendPropInfo("CBaseViewModel", "m_nModelIndex");
    oVmSeq = FindSendPropInfo("CBaseViewModel", "m_nSequence");
    oVmParity = FindSendPropInfo("CBaseViewModel", "m_nNewSequenceParity");

    if (oOrigin <= 0 || oRot <= 0 || oEye <= 0 || oViewZ <= 0 || oSeq <= 0 || oCycle <= 0 || oPose <= 0 || oFov <= 0 || oActive <= 0
        || oHealth <= 0 || oWorldModel <= 0 || oVmModel <= 0 || oVmSeq <= 0 || oVmParity <= 0)
        SetFailState("killcam: a network property is missing in this build");

    AddTempEntHook("Shotgun Shot", Kc_OnShot);
    AddTempEntHook("Explosion", Kc_OnBoom);
    AddNormalSoundHook(Kc_OnSound);
}

void Killcam_MapStart()
{
    g_RecTick = 0; g_ShotHead = 0; g_SndHead = 0; g_BoomHead = 0; g_KcActive = 0; g_LayerStride = 0; g_offOverlay = -1;
    for (int i = 0; i < sizeof(g_Rec); i++) g_Rec[i] = 0;
    for (int i = 0; i < KC_MAXSHOTS; i++) g_Shots[i].tick = -1;
    for (int i = 0; i < KC_MAXSNDS; i++) g_SndTick[i] = -1;
    for (int i = 0; i < KC_MAXGHOSTS; i++) { g_GhostEnt[i] = g_GhostGun[i] = INVALID_ENT_REFERENCE; g_GhostViewer[i] = 0; }
    for (int i = 0; i < sizeof(g_EntViewer); i++) g_EntViewer[i] = 0;
    for (int i = 0; i <= MaxClients; i++) { g_Kc[i].active = g_Kc[i].pending = false; g_Kc[i].cam = g_Kc[i].gun = INVALID_ENT_REFERENCE; }
    PrecacheModel("models/weapons/v_rif_ak47.mdl", true);
    PrecacheModel("models/weapons/w_bullet.mdl", true);
}

// ------------------------------------------------------------------------------------------------ recording
static int Base(int tick, int client) { return ((tick % REC_TICKS) * (MAXPLAYERS + 1) + client) * RF_SIZE; }
bool Kc_HaveFrame(int tick, int client) { return tick > g_RecTick - REC_TICKS && tick <= g_RecTick && tick > 0 && (g_Rec[Base(tick, client)] & RFL_ALIVE) != 0; }

void Kc_Record()
{
    g_RecTick++;
    int t = (g_RecTick % REC_TICKS) * (MAXPLAYERS + 1);
    for (int c = 1; c <= MaxClients; c++) {
        int b = (t + c) * RF_SIZE;
        if (!IsClientInGame(c) || !IsPlayerAlive(c)) { g_Rec[b] = 0; continue; }
        g_Rec[b + RF_X] = GetEntData(c, oOrigin);
        g_Rec[b + RF_Y] = GetEntData(c, oOrigin + 4);
        g_Rec[b + RF_Z] = GetEntData(c, oOrigin + 8);
        g_Rec[b + RF_PITCH] = GetEntData(c, oEye);
        g_Rec[b + RF_YAW] = GetEntData(c, oEye + 4);
        g_Rec[b + RF_BODYYAW] = GetEntData(c, oRot + 4);
        g_Rec[b + RF_VIEWZ] = GetEntData(c, oViewZ);
        g_Rec[b + RF_SEQ] = GetEntData(c, oSeq);
        g_Rec[b + RF_CYCLE] = GetEntData(c, oCycle);
        g_Rec[b + RF_POSE0] = GetEntData(c, oPose);
        g_Rec[b + RF_POSE1] = GetEntData(c, oPose + 4);
        g_Rec[b + RF_POSE2] = GetEntData(c, oPose + 8);
        int fov = GetEntData(c, oFov);
        g_Rec[b + RF_FOV] = fov;
        g_Rec[b + RF_HEALTH] = GetEntData(c, oHealth);
        int w = GetEntDataEnt2(c, oActive);
        g_Rec[b + RF_WMODEL] = w > 0 ? GetEntData(w, oWorldModel) : 0;
        if (oVm <= 0) oVm = FindDataMapInfo(c, "m_hViewModel");       // an array, so it has no direct send-prop offset
        int vm = GetEntDataEnt2(c, oVm);
        if (vm > 0) {
            g_Rec[b + RF_VMODEL] = GetEntData(vm, oVmModel, 2);
            g_Rec[b + RF_VSEQ] = GetEntData(vm, oVmSeq) | (GetEntData(vm, oVmParity) & 7) << 16;
        } else g_Rec[b + RF_VMODEL] = 0;
        g_Rec[b] = RFL_ALIVE | (fov > 0 && fov < 60 ? RFL_VMHIDE : 0);

        // overlay layers: read straight from the entity's CAnimationLayer vector
        int n = 0;
        if (g_LayerStride > 0) {
            int cnt = GetEntData(c, g_offOverlay + 12);
            Address p = view_as<Address>(GetEntData(c, g_offOverlay));
            if (p != Address_Null && cnt > 0 && cnt <= 15) {
                int l = b + RF_LAY;
                for (int i = 0; i < cnt && n < REC_LAYERS; i++, p += view_as<Address>(g_LayerStride)) {
                    int weight = LoadFromAddress(p + view_as<Address>(20), NumberType_Int32);
                    if (view_as<float>(weight) <= 0.004) continue;
                    int order = LoadFromAddress(p + view_as<Address>(60), NumberType_Int32);
                    if (order < 0 || order >= 15) continue;
                    g_Rec[l] = LoadFromAddress(p + view_as<Address>(8), NumberType_Int32) | order << 16;
                    g_Rec[l + 1] = LoadFromAddress(p + view_as<Address>(12), NumberType_Int32);
                    g_Rec[l + 2] = weight;
                    l += 3; n++;
                }
            }
        }
        g_Rec[b + RF_NLAY] = n;
    }
}

public Action Kc_OnShot(const char[] te, const int[] players, int num, float delay)
{
    Shot s;
    s.tick = g_RecTick;
    s.player = TE_ReadNum("m_iPlayer") + 1;
    TE_ReadVector("m_vecOrigin", s.org);
    s.pitch = TE_ReadFloat("m_vecAngles[0]"); s.yaw = TE_ReadFloat("m_vecAngles[1]");
    s.weapon = TE_ReadNum("m_iWeaponID"); s.mode = TE_ReadNum("m_iMode"); s.seed = TE_ReadNum("m_iSeed");
    s.inacc = TE_ReadFloat("m_fInaccuracy"); s.spread = TE_ReadFloat("m_fSpread");
    if (g_KcReplaying) return Plugin_Continue;                 // our own resend
    g_Shots[g_ShotHead % KC_MAXSHOTS] = s;
    g_ShotHead++;
    if (g_KcActive == 0) return Plugin_Continue;
    // live shots must not reach anyone who is watching the past
    int keep[MAXPLAYERS + 1], n;
    for (int i = 0; i < num; i++) if (!g_Kc[players[i]].active) keep[n++] = players[i];
    if (n == num) return Plugin_Continue;
    if (n > 0) Kc_SendShot(s, keep, n);
    return Plugin_Stop;
}

static const char BOOM_NUM[][] = {"m_nModelIndex", "m_nFrameRate", "m_nFlags", "m_chMaterialType", "m_nRadius", "m_nMagnitude"};
public Action Kc_OnBoom(const char[] te, const int[] players, int num, float delay)
{
    if (g_KcReplaying) return Plugin_Continue;
    int i = g_BoomHead++ % KC_MAXBOOM;
    g_BoomTick[i] = g_RecTick;
    TE_ReadVector("m_vecOrigin[0]", g_BoomPos[i]); TE_ReadVector("m_vecNormal", g_BoomNrm[i]);
    g_BoomScale[i] = TE_ReadFloat("m_fScale");
    for (int k = 0; k < sizeof(BOOM_NUM); k++) g_BoomInt[i][k] = TE_ReadNum(BOOM_NUM[k]);
    if (g_KcActive == 0) return Plugin_Continue;
    int keep[MAXPLAYERS + 1], n;
    for (int p = 0; p < num; p++) if (!g_Kc[players[p]].active) keep[n++] = players[p];
    if (n == num) return Plugin_Continue;
    if (n > 0) Kc_SendBoom(i, keep, n);
    return Plugin_Stop;
}
void Kc_SendBoom(int i, const int[] to, int n)
{
    g_KcReplaying = true;
    TE_Start("Explosion");
    TE_WriteVector("m_vecOrigin[0]", g_BoomPos[i]); TE_WriteVector("m_vecNormal", g_BoomNrm[i]);
    TE_WriteFloat("m_fScale", g_BoomScale[i]);
    for (int k = 0; k < sizeof(BOOM_NUM); k++) TE_WriteNum(BOOM_NUM[k], g_BoomInt[i][k]);
    TE_Send(to, n);
    g_KcReplaying = false;
}

void Kc_SendShot(Shot s, const int[] to, int n)
{
    g_KcReplaying = true;
    TE_Start("Shotgun Shot");
    TE_WriteVector("m_vecOrigin", s.org);
    TE_WriteFloat("m_vecAngles[0]", s.pitch); TE_WriteFloat("m_vecAngles[1]", s.yaw);
    TE_WriteNum("m_iWeaponID", s.weapon); TE_WriteNum("m_iMode", s.mode); TE_WriteNum("m_iSeed", s.seed);
    TE_WriteNum("m_iPlayer", s.player - 1);
    TE_WriteFloat("m_fInaccuracy", s.inacc); TE_WriteFloat("m_fSpread", s.spread);
    TE_Send(to, n);
    g_KcReplaying = false;
}

public Action Kc_OnSound(int clients[MAXPLAYERS], int &numClients, char sample[PLATFORM_MAX_PATH], int &entity, int &channel, float &volume, int &level, int &pitch, int &flags, char soundEntry[PLATFORM_MAX_PATH], int &seed)
{
    if (g_KcReplaying) return Plugin_Continue;
    if (entity > 0 && entity < 2048 && IsValidEntity(entity) && StrContains(sample, "radio/") == -1 && StrContains(sample, "bot/") == -1) {
        int i = g_SndHead % KC_MAXSNDS;
        g_SndHead++;
        g_SndTick[i] = g_RecTick; g_SndEnt[i] = entity; g_SndChan[i] = channel; g_SndLevel[i] = level; g_SndPitch[i] = pitch; g_SndVol[i] = volume;
        strcopy(g_SndName[i], sizeof(g_SndName[]), sample);
        GetEntPropVector(entity, Prop_Data, "m_vecAbsOrigin", g_SndPos[i]);
    }
    if (g_KcActive == 0) return Plugin_Continue;
    int n = 0;
    for (int i = 0; i < numClients; i++) if (!g_Kc[clients[i]].active) clients[n++] = clients[i];
    if (n == numClients) return Plugin_Continue;
    numClients = n;
    return n > 0 ? Plugin_Changed : Plugin_Stop;
}

// ------------------------------------------------------------------------------------------------ transmit rules
public Action Kc_GhostTransmit(int ent, int client) { return g_EntViewer[ent] == client ? Plugin_Continue : Plugin_Handled; }
public Action Kc_LiveTransmit(int ent, int client)
{
    if (!g_Kc[client].active || ent == client) return Plugin_Continue;
    return Plugin_Handled;
}
public Action Kc_RagdollTransmit(int ent, int client)          // the body stays away until the replay reaches the kill
{
    if (GetEdictFlags(ent) & FL_EDICT_ALWAYS) Kc_ClearAlways(ent);
    return g_Kc[client].pending || (g_Kc[client].active && !g_Kc[client].killShown) ? Plugin_Handled : Plugin_Continue;
}

void Kc_HookLive(bool on)
{
    for (int c = 1; c <= MaxClients; c++) {
        if (!IsClientInGame(c)) continue;
        if (on) SDKHook(c, SDKHook_SetTransmit, Kc_LiveTransmit); else SDKUnhook(c, SDKHook_SetTransmit, Kc_LiveTransmit);
    }
    char cls[32];
    for (int e = MaxClients + 1; e < GetMaxEntities(); e++) {
        if (!IsValidEdict(e) || !GetEdictClassname(e, cls, sizeof(cls)) || strncmp(cls, "weapon_", 7) != 0) continue;
        if (on) SDKHook(e, SDKHook_SetTransmit, Kc_LiveTransmit); else SDKUnhook(e, SDKHook_SetTransmit, Kc_LiveTransmit);
    }
}

void Killcam_EntityCreated(int ent, const char[] cls)
{
    if (StrEqual(cls, "cs_ragdoll")) {
        SDKHook(ent, SDKHook_SetTransmit, Kc_RagdollTransmit);
        SDKHook(ent, SDKHook_SpawnPost, Kc_ClearAlways);
        RequestFrame(NextFrame_ClearAlways, EntIndexToEntRef(ent));
    }
    else if (g_KcActive > 0 && strncmp(cls, "weapon_", 7) == 0) SDKHook(ent, SDKHook_SetTransmit, Kc_LiveTransmit);
}
/* Entities flagged FL_EDICT_ALWAYS bypass SetTransmit completely, so the flag has to go before the hook means anything. */
public void Kc_ClearAlways(int ent) { SetEdictFlags(ent, GetEdictFlags(ent) & ~FL_EDICT_ALWAYS); }
void NextFrame_ClearAlways(int ref) { int e = EntRefToEntIndex(ref); if (e != INVALID_ENT_REFERENCE) Kc_ClearAlways(e); }
void Killcam_EntityDestroyed(int ent) { if (ent > 0 && ent < sizeof(g_EntViewer)) g_EntViewer[ent] = 0; }

// ------------------------------------------------------------------------------------------------ ghosts
static int MakeGhost(int slot)
{
    int e = CreateEntityByName("funCBaseFlex");
    if (e == -1) return -1;
    SetEntityModel(e, "models/player/t_phoenix.mdl");
    DispatchSpawn(e);
    SetEntProp(e, Prop_Send, "m_nSolidType", 0);
    SetEntProp(e, Prop_Send, "m_usSolidFlags", 4);
    SetEntProp(e, Prop_Data, "m_bClientSideAnimation", 0);
    SetEntPropFloat(e, Prop_Send, "m_flPlaybackRate", 0.0);
    if (g_hSetNumOverlays != null) {
        SDKCall(g_hSetNumOverlays, e, 15);
        if (g_LayerStride == 0) Kc_Calibrate(e);
    }
    int g = CreateEntityByName("prop_dynamic_override");
    DispatchKeyValue(g, "model", "models/weapons/w_rif_ak47.mdl");
    DispatchKeyValue(g, "solid", "0");
    DispatchSpawn(g);
    SetVariantString("!activator"); AcceptEntityInput(g, "SetParent", e, e);
    SetEntProp(g, Prop_Send, "m_fEffects", 1 | 128 | 512);     // bone merge onto the ghost's hands
    SetEntPropVector(g, Prop_Send, "m_vecOrigin", view_as<float>({0.0, 0.0, 0.0}));
    SDKHook(e, SDKHook_SetTransmit, Kc_GhostTransmit);
    SDKHook(g, SDKHook_SetTransmit, Kc_GhostTransmit);
    g_GhostEnt[slot] = EntIndexToEntRef(e); g_GhostGun[slot] = EntIndexToEntRef(g);
    g_GhostModel[slot] = g_GhostGunModel[slot] = 0;
    return e;
}

/* sizeof(CAnimationLayer) differs between builds. Fresh layers all have m_nOrder == 15 at offset 60, so the
 * distance between those values is the stride. */
void Kc_Calibrate(int e)
{
    g_offOverlay = FindDataMapInfo(e, "m_AnimOverlay");
    Address p = view_as<Address>(GetEntData(e, g_offOverlay));
    int cnt = GetEntData(e, g_offOverlay + 12);
    if (p == Address_Null || cnt != 15) { LogError("killcam: overlay vector not understood (count %d)", cnt); return; }
    for (int s = 64; s <= 128; s += 4) {
        bool ok = true;
        for (int i = 0; i < 15 && ok; i++) ok = LoadFromAddress(p + view_as<Address>(i * s + 60), NumberType_Int32) == 15;
        if (ok) { g_LayerStride = s; LogMessage("killcam: animation layer stride %d, vector at %d", s, g_offOverlay); return; }
    }
    LogError("killcam: could not determine the animation layer size");
}

static int AcquireGhost(int viewer, int player)
{
    int cap = cvKcGhosts.IntValue, used, slot = -1;
    for (int i = 0; i < KC_MAXGHOSTS; i++) { if (g_GhostViewer[i]) used++; else if (slot == -1) slot = i; }
    if (used >= cap || slot == -1) return -1;
    int e = EntRefToEntIndex(g_GhostEnt[slot]);
    if (e == INVALID_ENT_REFERENCE || EntRefToEntIndex(g_GhostGun[slot]) == INVALID_ENT_REFERENCE) {
        if (e != INVALID_ENT_REFERENCE) RemoveEntity(e);
        if (MakeGhost(slot) == -1) return -1;
    }
    g_GhostViewer[slot] = viewer; g_GhostOf[slot] = player; g_GhostShown[slot] = false;
    return slot;
}

static void ShowGhost(int slot, bool show)
{
    if (g_GhostShown[slot] == show) return;
    g_GhostShown[slot] = show;
    int e = EntRefToEntIndex(g_GhostEnt[slot]), g = EntRefToEntIndex(g_GhostGun[slot]);
    if (e != INVALID_ENT_REFERENCE) g_EntViewer[e] = show ? g_GhostViewer[slot] : -1;
    if (g != INVALID_ENT_REFERENCE) g_EntViewer[g] = show ? g_GhostViewer[slot] : -1;
}
static void ReleaseGhosts(int viewer)
{
    for (int i = 0; i < KC_MAXGHOSTS; i++) if (g_GhostViewer[i] == viewer) { ShowGhost(i, false); g_GhostViewer[i] = 0; }
}

static void PoseGhost(int slot, int b)
{
    int e = EntRefToEntIndex(g_GhostEnt[slot]), g = EntRefToEntIndex(g_GhostGun[slot]);
    if (e == INVALID_ENT_REFERENCE || g == INVALID_ENT_REFERENCE) return;
    int mdl = g_RecModel[g_GhostOf[slot]];
    if (mdl != g_GhostModel[slot] && mdl > 0) { SetEntProp(e, Prop_Send, "m_nModelIndex", mdl); g_GhostModel[slot] = mdl; }
    int gun = g_Rec[b + RF_WMODEL];
    if (gun != g_GhostGunModel[slot] && gun > 0) { SetEntProp(g, Prop_Send, "m_nModelIndex", gun); g_GhostGunModel[slot] = gun; }
    float o[3], a[3];
    o[0] = view_as<float>(g_Rec[b + RF_X]); o[1] = view_as<float>(g_Rec[b + RF_Y]); o[2] = view_as<float>(g_Rec[b + RF_Z]);
    a[1] = view_as<float>(g_Rec[b + RF_BODYYAW]);
    TeleportEntity(e, o, a, NULL_VECTOR);
    SetEntData(e, oSeq, g_Rec[b + RF_SEQ], 4, true);
    SetEntData(e, oCycle, g_Rec[b + RF_CYCLE], 4, true);
    SetEntData(e, oPose, g_Rec[b + RF_POSE0], 4, true);
    SetEntData(e, oPose + 4, g_Rec[b + RF_POSE1], 4, true);
    SetEntData(e, oPose + 8, g_Rec[b + RF_POSE2], 4, true);
    if (g_LayerStride > 0) {
        Address p = view_as<Address>(GetEntData(e, g_offOverlay));
        int n = g_Rec[b + RF_NLAY], l = b + RF_LAY;
        for (int i = 0; i < REC_LAYERS; i++, l += 3, p += view_as<Address>(g_LayerStride)) {
            if (i < n) {
                StoreToAddress(p + view_as<Address>(8), g_Rec[l] & 0xFFFF, NumberType_Int32);
                StoreToAddress(p + view_as<Address>(60), g_Rec[l] >> 16, NumberType_Int32);
                StoreToAddress(p + view_as<Address>(12), g_Rec[l + 1], NumberType_Int32);
                StoreToAddress(p + view_as<Address>(20), g_Rec[l + 2], NumberType_Int32);
            } else {
                StoreToAddress(p + view_as<Address>(20), 0, NumberType_Int32);
                StoreToAddress(p + view_as<Address>(60), 15, NumberType_Int32);
            }
        }
        ChangeEdictState(e, 0);
    }
}

// ------------------------------------------------------------------------------------------------ playback
static void EyeOf(int b, float o[3], float a[3])
{
    o[0] = view_as<float>(g_Rec[b + RF_X]); o[1] = view_as<float>(g_Rec[b + RF_Y]);
    o[2] = view_as<float>(g_Rec[b + RF_Z]) + view_as<float>(g_Rec[b + RF_VIEWZ]);
    a[0] = view_as<float>(g_Rec[b + RF_PITCH]); a[1] = view_as<float>(g_Rec[b + RF_YAW]); a[2] = 0.0;
}

/* Called from the death event. killer may be dead already (grenades). */
void Killcam_Death(int victim, int killer, const char[] weapon)
{
    if (!cvKcOn.BoolValue || (IsFakeClient(victim) && victim > cvKcBotTest.IntValue)) return;
    if (killer < 1 || killer == victim) return;                  // suicide or world damage: nobody's view to show
    KcView k;
    k = g_Kc[victim];
    if (k.active) Killcam_Stop(victim);
    k.pending = true; k.active = false; k.killer = killer; k.killerUid = GetClientUserId(killer);
    k.killTick = g_RecTick;
    k.killerHp = IsPlayerAlive(killer) ? GetClientHealth(killer) : 0;
    strcopy(k.weapon, sizeof(k.weapon), weapon);
    k.grenade = StrContains(weapon, "grenade") != -1;
    g_Kc[victim] = k;
}

static void Start(int v)
{
    KcView k;
    k = g_Kc[v];
    k.pending = false;
    int lead = RoundToNearest(cvKcLead.FloatValue / GetTickInterval());
    k.firstTick = k.killTick - lead;
    // A killer who spawned or joined less than `lead` ago has no older frames: hold the first one we have.
    int first = k.firstTick;
    while (first <= k.killTick && !Kc_HaveFrame(first, k.killer)) first++;
    if (first > k.killTick) {                                    // killer was dead for the whole window
        int last = k.firstTick;
        while (last > g_RecTick - REC_TICKS && !Kc_HaveFrame(last, k.killer)) last--;
        if (!Kc_HaveFrame(last, k.killer)) { g_Kc[v] = k; return; }
    }
    int cam = CreateEntityByName("prop_dynamic_override");
    if (cam == -1) { g_Kc[v] = k; return; }
    DispatchKeyValue(cam, "model", "models/weapons/w_bullet.mdl");
    DispatchKeyValue(cam, "solid", "0");
    DispatchSpawn(cam);
    SetEntityRenderMode(cam, RENDER_NONE);
    SDKHook(cam, SDKHook_SetTransmit, Kc_GhostTransmit);
    g_EntViewer[cam] = v;
    k.cam = EntIndexToEntRef(cam);
    k.gun = MakeCameraGun(cam); k.gunModel = 0; k.gunReset = false;
    k.startedAt = g_RecTick; k.killShown = false; k.lastVSeq = -1; k.lastFov = -1;
    k.shotCursor = g_ShotHead > KC_MAXSHOTS ? g_ShotHead - KC_MAXSHOTS : 0;
    while (k.shotCursor < g_ShotHead && g_Shots[k.shotCursor % KC_MAXSHOTS].tick < k.firstTick) k.shotCursor++;
    k.sndCursor = g_SndHead > KC_MAXSNDS ? g_SndHead - KC_MAXSNDS : 0;
    while (k.sndCursor < g_SndHead && g_SndTick[k.sndCursor % KC_MAXSNDS] < k.firstTick) k.sndCursor++;
    k.boomCursor = g_BoomHead > KC_MAXBOOM ? g_BoomHead - KC_MAXBOOM : 0;
    while (k.boomCursor < g_BoomHead && g_BoomTick[k.boomCursor % KC_MAXBOOM] < k.firstTick) k.boomCursor++;
    k.active = true;
    if (g_KcActive++ == 0) Kc_HookLive(true);
    g_Kc[v] = k;
    g_KcSeen[v]++;
    PickGhosts(v);
    Step(v);
    SetClientViewEntity(v, cam);
}

/* The victim always gets a ghost. Everyone else is ranked by how central and close they are in the killer's view at
 * five moments of the clip; line of sight is only traced for the best few. */
static void PickGhosts(int v)
{
    int killer = g_Kc[v].killer, t0 = g_Kc[v].firstTick, t1 = g_Kc[v].killTick;
    AcquireGhost(v, v);
    float score[MAXPLAYERS + 1];
    int order[MAXPLAYERS + 1], n;
    for (int c = 1; c <= MaxClients; c++) {
        if (c == v || c == killer) continue;
        float best = 0.0;
        for (int i = 0; i <= 4; i++) {
            int t = t0 + (t1 - t0) * i / 4;
            if (!Kc_HaveFrame(t, c) || !Kc_HaveFrame(t, killer)) continue;
            float o[3], a[3], p[3], f[3], d[3];
            EyeOf(Base(t, killer), o, a); EyeOf(Base(t, c), p, d);
            GetAngleVectors(a, f, NULL_VECTOR, NULL_VECTOR);
            SubtractVectors(p, o, d);
            float dist = NormalizeVector(d, d), cosang = GetVectorDotProduct(d, f);
            if (cosang < 0.35 && dist > 150.0) continue;
            float s = (cosang + 0.2) * 1000.0 / (dist + 250.0);
            if (s > best) best = s;
        }
        if (best > 0.0) { score[c] = best; order[n++] = c; }
    }
    for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) if (score[order[j]] > score[order[i]]) { int x = order[i]; order[i] = order[j]; order[j] = x; }
    int want = cvKcPerView.IntValue - 1, got, traces;
    for (int i = 0; i < n && got < want && traces < 24; i++) {
        bool vis = false;
        for (int s = 0; s <= 2 && !vis; s++) {
            int t = t0 + (t1 - t0) * s / 2;
            if (!Kc_HaveFrame(t, order[i]) || !Kc_HaveFrame(t, killer)) continue;
            float o[3], a[3], p[3];
            EyeOf(Base(t, killer), o, a); EyeOf(Base(t, order[i]), p, a);
            TR_TraceRayFilter(o, p, MASK_VISIBLE, RayType_EndPoint, Kc_TraceWorld);
            traces++;
            vis = !TR_DidHit();
        }
        if (vis || i < 2) { if (AcquireGhost(v, order[i]) == -1) break; got++; }
    }
}
public bool Kc_TraceWorld(int ent, int mask) { return ent == 0; }

static void Step(int v)
{
    KcView k;
    k = g_Kc[v];
    int live = g_RecTick - k.startedAt, t = k.firstTick + live;
    int cam = EntRefToEntIndex(k.cam);
    int tail = RoundToNearest(cvKcTail.FloatValue / GetTickInterval());
    if (cam == INVALID_ENT_REFERENCE || t > k.killTick + tail || t <= g_RecTick - REC_TICKS) { Killcam_Stop(v); return; }

    // camera: the killer's recorded eyes, held still after the kill so the body can be seen falling
    int ct = t > k.killTick ? k.killTick : t;
    if (!Kc_HaveFrame(ct, k.killer)) {
        int u = ct;
        while (u <= k.killTick && !Kc_HaveFrame(u, k.killer)) u++;
        if (u > k.killTick) { u = ct; while (u > g_RecTick - REC_TICKS && !Kc_HaveFrame(u, k.killer)) u--; }
        ct = u;
    }
    if (Kc_HaveFrame(ct, k.killer)) {
        int b = Base(ct, k.killer);
        float o[3], a[3];
        EyeOf(b, o, a);
        if (ct != t && t <= k.killTick && ct < t) LookAtVictim(v, t, o, a);       // killer already dead: hold and watch the victim
        TeleportEntity(cam, o, a, NULL_VECTOR);
        ShowWeapon(v, k, b, ct == (t > k.killTick ? k.killTick : t));
    }
    if (t < k.killTick + 5) SeatVictim(v, k.killTick);
    for (int i = 0; i < KC_MAXGHOSTS; i++) {
        if (g_GhostViewer[i] != v) continue;
        int p = g_GhostOf[i];
        bool on = Kc_HaveFrame(t, p) && !(p == v && t > k.killTick);
        if (on) PoseGhost(i, Base(t, p));
        ShowGhost(i, on);
    }
    int me[1];
    me[0] = v;
    while (k.shotCursor < g_ShotHead) {
        int i = k.shotCursor % KC_MAXSHOTS;
        if (g_Shots[i].tick > t) break;
        Shot s;
        s = g_Shots[i];
        Kc_SendShot(s, me, 1);
        k.shotCursor++;
    }
    while (k.boomCursor < g_BoomHead && g_BoomTick[k.boomCursor % KC_MAXBOOM] <= t) Kc_SendBoom(k.boomCursor++ % KC_MAXBOOM, me, 1);
    while (k.sndCursor < g_SndHead) {
        int i = k.sndCursor % KC_MAXSNDS;
        if (g_SndTick[i] > t) break;
        float o[3];
        GetEntPropVector(cam, Prop_Data, "m_vecAbsOrigin", o);
        if (GetVectorDistance(o, g_SndPos[i], true) < 1800.0 * 1800.0) {
            g_KcReplaying = true;
            EmitSoundToClient(v, g_SndName[i], SOUND_FROM_WORLD, g_SndChan[i], g_SndLevel[i], SND_NOFLAGS, g_SndVol[i], g_SndPitch[i], -1, g_SndPos[i]);
            g_KcReplaying = false;
        }
        k.sndCursor++;
    }
    if (!k.killShown && t >= k.killTick) { k.killShown = true; PlaceRagdoll(v, k.killTick); }
    if (live % 16 == 0) Overlay(v, k);
    g_Kc[v] = k;
}

/* A dead player's origin jumps to eye height, and the late-revealed body would start from there. Put it where the
 * victim really stood on their last recorded tick. */
static void PlaceRagdoll(int v, int killTick)
{
    int rag = GetEntPropEnt(v, Prop_Send, "m_hRagdoll"), t = killTick;
    if (rag < 1) return;
    while (t > killTick - 20 && !Kc_HaveFrame(t, v)) t--;
    if (!Kc_HaveFrame(t, v)) return;
    float o[3];
    for (int i = 0; i < 3; i++) o[i] = view_as<float>(g_Rec[Base(t, v) + RF_X + i]);
    SetEntPropVector(rag, Prop_Send, "m_vecRagdollOrigin", o);
    TeleportEntity(rag, o, NULL_VECTOR, NULL_VECTOR);
}
static void SeatVictim(int v, int killTick)          // the client poses the body from the dead player's own position
{
    int t = killTick;
    while (t > killTick - 20 && !Kc_HaveFrame(t, v)) t--;
    if (!Kc_HaveFrame(t, v)) return;
    float o[3], cur[3];
    for (int i = 0; i < 3; i++) o[i] = view_as<float>(g_Rec[Base(t, v) + RF_X + i]);
    GetClientAbsOrigin(v, cur);
    if (GetVectorDistance(o, cur, true) > 1.0) TeleportEntity(v, o, NULL_VECTOR, view_as<float>({0.0, 0.0, 0.0}));
}

/* The killer died before the kill landed, so there are no eyes to follow. Hold their last position, turned to the victim. */
static void LookAtVictim(int v, int t, float o[3], float a[3])
{
    if (!Kc_HaveFrame(t, v)) return;
    float p[3], x[3], d[3];
    EyeOf(Base(t, v), p, x);
    SubtractVectors(p, o, d);
    GetVectorAngles(d, a);
}

/* First-person weapon. The client never draws real view models while the view entity is not a player slot
 * (CViewRender::ShouldDrawViewModel), so the killer's v_ model rides on the camera as a prop. It is pulled back a little
 * because the world is drawn with a wider FOV than view models are. */
static void ShowWeapon(int v, KcView k, int b, bool moving)
{
    int fov = g_Rec[b + RF_FOV];
    if (fov != k.lastFov) { SetEntProp(v, Prop_Send, "m_iFOV", fov); k.lastFov = fov; }
    int g = EntRefToEntIndex(k.gun);
    if (g == INVALID_ENT_REFERENCE) return;
    int mdl = g_Rec[b + RF_VMODEL];
    bool hide = !moving || (g_Rec[b] & RFL_VMHIDE) != 0 || mdl == 0;
    g_EntViewer[g] = hide ? -1 : v;
    if (hide) return;
    int q = g_Rec[b + RF_VSEQ];
    if (mdl != k.gunModel) { SetEntProp(g, Prop_Send, "m_nModelIndex", mdl); k.gunModel = mdl; k.lastVSeq = -1; }
    if (q != k.lastVSeq) {
        SetEntProp(g, Prop_Send, "m_nSequence", q & 0xFFFF);
        SetEntProp(g, Prop_Send, "m_nNewSequenceParity", (GetEntProp(g, Prop_Send, "m_nNewSequenceParity") + 1) & 7);
        SetEntProp(g, Prop_Send, "m_nResetEventsParity", (GetEntProp(g, Prop_Send, "m_nResetEventsParity") + 1) & 7);
        k.gunReset = !k.gunReset;
        SetEntProp(g, Prop_Send, "m_bClientSideFrameReset", k.gunReset);
        k.lastVSeq = q;
    }
}

static int MakeCameraGun(int cam)
{
    int g = CreateEntityByName("prop_dynamic_override");
    if (g == -1) return INVALID_ENT_REFERENCE;
    DispatchKeyValue(g, "model", "models/weapons/v_rif_ak47.mdl");
    DispatchKeyValue(g, "solid", "0");
    DispatchKeyValue(g, "disableshadows", "1");
    DispatchSpawn(g);
    SetVariantString("!activator"); AcceptEntityInput(g, "SetParent", cam, cam);
    float o[3];
    float sz = cvKcGunSize.FloatValue; o[0] = cvKcGunX.FloatValue * sz; o[2] = cvKcGunZ.FloatValue * sz; SetEntPropFloat(g, Prop_Send, "m_flModelScale", sz);
    TeleportEntity(g, o, view_as<float>({0.0, 0.0, 0.0}), NULL_VECTOR);
    SetEntProp(g, Prop_Send, "m_bClientSideAnimation", 1);
    SetEntPropFloat(g, Prop_Send, "m_flPlaybackRate", 1.0);
    SDKHook(g, SDKHook_SetTransmit, Kc_GhostTransmit);
    g_EntViewer[g] = -1;                                         // hidden until the first recorded weapon is applied
    return EntIndexToEntRef(g);
}

static void Overlay(int v, KcView k)
{
    char name[MAX_NAME_LENGTH], w[32];
    int killer = GetClientOfUserId(k.killerUid);
    if (killer) GetClientName(killer, name, sizeof(name)); else name = "a player who left";
    strcopy(w, sizeof(w), k.weapon);
    for (int i = 0; w[i]; i++) w[i] = CharToUpper(w[i]);
    SetHudTextParams(-1.0, 0.12, 0.5, 255, 196, 64, 255, 0, 0.0, 0.0, 0.0);
    ShowSyncHudText(v, g_KcHud, "KILLCAM\n%s   |   %s   |   %d HP\n[USE] skip", name, w, k.killerHp);
}

void Killcam_Stop(int v)
{
    g_Kc[v].pending = false;
    if (!g_Kc[v].active) return;
    g_Kc[v].active = false;
    int cam = EntRefToEntIndex(g_Kc[v].cam);
    if (IsClientInGame(v)) {
        SetClientViewEntity(v, v);
        SetEntProp(v, Prop_Send, "m_iFOV", 0);
        ClearSyncHud(v, g_KcHud);
    }
    ReleaseGhosts(v);
    int gun = EntRefToEntIndex(g_Kc[v].gun);
    if (gun != INVALID_ENT_REFERENCE) RemoveEntity(gun);
    if (cam != INVALID_ENT_REFERENCE) RemoveEntity(cam);
    g_Kc[v].gun = INVALID_ENT_REFERENCE; g_Kc[v].cam = INVALID_ENT_REFERENCE;
    if (--g_KcActive == 0) Kc_HookLive(false);
}

void Killcam_StopAll() { for (int c = 1; c <= MaxClients; c++) Killcam_Stop(c); }
void Killcam_Frame()
{
    if (g_hSetNumOverlays != null && g_LayerStride == 0 && g_RecTick == 60) MakeGhost(0);     // calibrate before the first kill
    Kc_Record();
    for (int c = 1; c <= MaxClients; c++) {
        if (g_Kc[c].pending) { if (IsClientInGame(c) && !IsPlayerAlive(c)) Start(c); else g_Kc[c].pending = false; }
        else if (g_Kc[c].active) Step(c);
    }
}
void Killcam_Use(int client) { if (g_Kc[client].active && g_RecTick - g_Kc[client].startedAt > 10) Killcam_Stop(client); }
