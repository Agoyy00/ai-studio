import re
import random
from config import VISUAL_STYLES


class ArtDirectorAgent:
    """Karyawan AI: Art Director & 3D Scene Choreographer

    Menghubungkan naskah (voiceover + visual_prompt) ke arahan panggung 3D (`stage`):
    environment, aksi karakter ekspresif, sudut kamera sinematik, cast tambahan,
    properti, dan makhluk 3D — menggunakan pencocokan kata utuh (word-boundary)
    tanpa tercampur style suffix.
    """

    def __init__(self):
        self.role = "Art Director"

    def _has_word(self, text: str, words: list) -> bool:
        for w in words:
            if re.search(rf"\b{re.escape(w)}\b", text):
                return True
        return False

    def _infer_stage(self, sc: dict, prev_action: str = None, prev_shot: str = None) -> dict:
        vo = (sc.get("voiceover") or "").lower()
        vp = (sc.get("visual_prompt") or "").lower()
        story_text = f"{vo} {vp}"
        scene_id = int(sc.get("scene_id", 1))

        # 1. Detect Environment
        env = "school_courtyard"
        if self._has_word(story_text, ["bedroom", "kamar", "mirror", "curtain", "tirai", "pajamas", "kasur", "bed"]):
            env = "bedroom"
        elif self._has_word(story_text, ["kitchen", "dapur", "toast", "roti", "kantin", "cafeteria"]):
            env = "kitchen"
        elif self._has_word(story_text, ["lab", "underground", "bawah tanah", "capsule", "kapsul", "holographic"]):
            env = "dark_lab"
        elif self._has_word(story_text, ["classroom", "kelas", "desk", "meja", "sebangku", "blackboard"]):
            env = "classroom_storm" if self._has_word(story_text, ["hitam pekat", "pitch black", "lightning", "storm", "badai"]) else "classroom"
        elif self._has_word(story_text, ["hallway", "koridor", "locker", "loker", "scanner", "alarm", "gudang", "pintu"]):
            env = "school_hallway"
        elif self._has_word(story_text, ["monster", "storm", "lightning", "gelap", "black sky", "hitam pekat", "portal", "ledakan"]):
            env = "storm_sky"
        elif self._has_word(story_text, ["city", "kota", "street", "jalanan", "sidewalk", "trotoar", "bulldog", "anjing"]):
            env = "city_street"

        # 2. Detect Action (word-boundary only! Tidak akan pernah kena "ran" di "vibrant")
        action_rules = [
            ("phone_call", ["smartphone", "phone", "nelpon", "telepon", "bilang ke nyokap"]),
            ("peek_window", ["peeking", "mengintip", "ngintip", "curtains", "tirai", "out the classroom window", "out the window"]),
            ("think_bulb", ["lightbulb", "muter cepet", "ide", "mikir", "determined"]),
            ("point_shout", ["teriak kenceng", "shouting loudly", "cupping hands", "mengaum", "menunjuk"]),
            ("heroic_charge", ["floating", "melayang", "shockwave", "ledakan", "anti-materi", "erupts", "streams of golden energy", "cahaya terang"]),
            ("shocked_jump", ["shocked", "kaget", "utterly shocked", "terrified", "jumping backward", "ambles"]),
            ("shrug_awkward", ["shrugging", "menurut kalian", "komentar", "apa lagi nih"]),
            ("bullied_sad", ["diketawain", "bullies", "mengejek", "nahan emosi", "dihina"]),
            ("cower_fear", ["tumbang", "panik", "cower", "exhausted", "coughing", "sweatdropping", "terpental", "berdiri di sana"]),
            ("sit_gloomy", ["sitting alone", "sendirian", "empty corner", "murung", "gloomy", "dijauhin"]),
            ("sit_desk", ["sitting", "duduk", "sebangku"]),
            ("run_panic", ["sprinting", "fleeing", "chasing", "lari", "kabur", "berlarian", "dikejar"]),
            ("walk_confident", ["walking", "stepping forward", "jalan", "maju", "coolly", "placing his hand", "deketin"]),
            ("look_around", ["looking around", "nervously", "menoleh", "noleh", "turning around", "wide-eyed", "looking up", "gelisah", "nengok"]),
            ("celebrate", ["celebrating", "kabur ngacir", "seluruh sekolah", "menang"]),
        ]
        action = "talking_gesture"
        for act, kws in action_rules:
            if self._has_word(story_text, kws):
                action = act
                break

        # Cegah dua adegan berturut-turut mengulang aksi yang sama
        if action == prev_action:
            alt_pool = ["talking_gesture", "look_around", "walk_confident", "idle_confused"]
            action = next((a for a in alt_pool if a != prev_action), "talking_gesture")

        # 3. Detect Creatures
        creature = ""
        if self._has_word(story_text, ["kucing oren", "orange cat", "tabby cat"]) and self._has_word(story_text, ["t-rex", "trex", "dinosaurus"]):
            creature = "giant_cat_vs_trex"
        elif self._has_word(story_text, ["kucing oren raksasa", "segede gedung", "segede gaban", "giant cute orange cat", "massive fluffy orange cat"]):
            creature = "giant_cat"
        elif self._has_word(story_text, ["t-rex", "trex", "dinosaurus", "dinosaur"]):
            creature = "trex_attack" if self._has_word(story_text, ["mobil", "sedan", "car", "sniffing", "makan"]) else "trex_outside"
        elif self._has_word(story_text, ["monster bayangan", "shadow monster", "shadow figure"]):
            creature = "shadow_monster_shatter" if self._has_word(story_text, ["shattering", "hancur", "penghancur", "anti-materi"]) else "shadow_monster"
        elif self._has_word(story_text, ["bulldog", "anjing"]):
            creature = "angry_dog"
        elif self._has_word(story_text, ["elephant", "gajah"]):
            creature = "floating_blue_cube"

        # 4. Detect Props & Head Badges
        props = []
        if self._has_word(story_text, ["mirror", "cermin", "ngaca"]):
            props.append("mirror")
        if self._has_word(story_text, ["sedan", "mobil"]):
            props.append("red_car")
        if self._has_word(story_text, ["scanner", "pintu", "terkunci", "unlocking"]):
            props.append("security_door_open" if self._has_word(story_text, ["unlocking", "hijau terang", "kebuka"]) else "security_door")
        if self._has_word(story_text, ["alarm", "emergency", "merah terang"]):
            props.append("alarm_red")
        if action == "think_bulb":
            props.append("lightbulb")
        if self._has_word(story_text, ["toast", "roti"]):
            props.append("toast_plate")
        if self._has_word(story_text, ["sparks", "ledakan", "explosion", "shockwave"]):
            props.append("explosion_sparks")

        head_badge = ""
        if self._has_word(story_text, ["999", "minus"]):
            if self._has_word(story_text, ["hijau", "emerald", "sejak hari itu"]):
                head_badge = "num_-999_green"
            else:
                head_badge = "num_-999"
        elif self._has_word(story_text, ["aura", "halo"]):
            if self._has_word(story_text, ["anti-materi", "black-and-gold"]):
                head_badge = "black_gold_aura"
            elif self._has_word(story_text, ["golden halo behind him", "seluruh sekolah cuma bisa melongo"]):
                head_badge = "gold_aura"
            elif self._has_word(story_text, ["other students", "ketua kelas", "jenius", "bullies", "temen sebangku"]):
                head_badge = "others_aura"

        # 5. Detect Extra Cast
        extra_actors = []
        extra_action = "idle"
        if self._has_word(story_text, ["vina", "cewek", "gadis", "nyokap"]):
            extra_actors.append("Kotak_Sari")
        if self._has_word(story_text, ["guru", "kepala sekolah", "principal", "teacher"]):
            extra_actors.append("Kotak_PakJoko")
        if self._has_word(story_text, ["kucing", "cat"]) and "giant_cat" not in creature:
            extra_actors.append("Kotak_Oyen")
        if self._has_word(story_text, ["students", "classmates", "crowd", "temen", "murid", "sebangku", "ketua kelas", "bullies", "people"]):
            for candidate in ("Kotak_Sari", "Kotak_Boti"):
                if candidate not in extra_actors:
                    extra_actors.append(candidate)

        if self._has_word(story_text, ["laughing", "diketawain", "pointing", "mengejek", "ngetawain"]):
            extra_action = "laugh_point"
        elif self._has_word(story_text, ["melongo", "awe", "terdiam", "terkejut"]):
            extra_action = "awe_gasp"
        elif self._has_word(story_text, ["tumbang", "fallen"]):
            extra_action = "knocked_down"
        elif self._has_word(story_text, ["flee", "fleeing", "kabur", "berlarian", "terbirit"]):
            extra_action = "flee"
        elif self._has_word(story_text, ["cower", "terrified", "panik"]):
            extra_action = "cower_fear"
        elif extra_actors:
            extra_action = "talking_gesture" if scene_id % 2 == 0 else "look_around"

        vfx = ""
        if self._has_word(story_text, ["menyedot", "draining", "hisap"]):
            vfx = "aura_drain"
        elif self._has_word(story_text, ["anti-materi", "shockwave", "ledakan", "shattering"]):
            vfx = "antimatter_burst"
        elif self._has_word(story_text, ["nyamuk", "dust cloud"]):
            vfx = "mosquito_dust"
        elif self._has_word(story_text, ["scan", "holographic"]):
            vfx = "laser_scan"

        creature_action = ""
        if creature == "shadow_monster":
            if self._has_word(story_text, ["mundur", "recoil", "takut"]):
                creature_action = "recoil_fear"
            elif self._has_word(story_text, ["menyedot", "draining"]):
                creature_action = "roar_drain"
            else:
                creature_action = "advance"

        face_target = ""
        if env == "classroom_storm" and action == "peek_window":
            face_target = "back_window"
        elif "mirror" in props:
            face_target = "mirror"

        # 6. Cinematic Camera Shot Selection
        if creature in ("giant_cat_vs_trex", "shadow_monster") or action in ("run_panic",) and len(extra_actors) >= 2:
            shot = "wide_establishing"
        elif action in ("heroic_charge", "heroic_pose"):
            shot = "dramatic_orbit"
        elif action in ("point_shout", "celebrate") or creature == "giant_cat":
            shot = "low_angle_epic"
        elif action in ("peek_window",) or creature in ("trex_outside",):
            shot = "over_shoulder"
        elif action in ("think_bulb", "shocked_jump", "sit_gloomy") and not extra_actors:
            shot = "closeup_face"
        elif action in ("run_panic", "walk_confident") and not extra_actors and not creature:
            shot = "side_tracking"
        elif extra_actors and action in ("phone_call", "sit_desk", "bullied_sad", "talking_gesture"):
            shot = "two_shot_dialogue"
        else:
            shot = "medium_front"

        if shot == prev_shot and shot == "medium_front":
            shot = "two_shot_dialogue" if extra_actors else "low_angle_epic"

        return {
            "character_model": "Kotak_Bimo",
            "environment": env,
            "action": action,
            "camera_shot": shot,
            "extra_actors": extra_actors[:2],
            "extra_action": extra_action,
            "props": props,
            "creature": creature,
            "creature_action": creature_action,
            "head_badge": head_badge,
            "vfx": vfx,
            "face_target": face_target,
        }

    def compose_prompts(self, scenes: list, style_key: str = "blender-3d", character_sheet: str = None) -> list:
        print(f"🎬 [{self.role}]: Menyusun arahan panggung 3D (aksi, set, properti & kamera sinematik) untuk {len(scenes)} adegan...")
        style_suffix = VISUAL_STYLES.get(style_key, VISUAL_STYLES.get("blender-3d", ""))
        char_desc = character_sheet or "blocky cubic character Kotak_Bimo, simple geometric style"

        enhanced_scenes = []
        prev_action = None
        prev_shot = None

        for sc in scenes:
            sc_copy = dict(sc)
            raw_action = sc.get("visual_prompt", "")
            sc_copy["composed_prompt"] = (
                f"{char_desc}, {raw_action}, {style_suffix}, "
                f"vertical 9:16 portrait composition, vibrant cinematic lighting"
            )

            # Jika Scriptwriter sudah mendefinisikan `stage`, gunakan langsung tanpa membocorkan creature/props tebakan
            explicit_stage = sc.get("stage") if isinstance(sc.get("stage"), dict) else None
            if explicit_stage:
                merged_stage = {
                    "character_model": explicit_stage.get("character_model", "Kotak_Bimo"),
                    "environment": explicit_stage.get("environment", "school_courtyard"),
                    "action": explicit_stage.get("action", "talking_gesture"),
                    "camera_shot": explicit_stage.get("camera_shot", "medium_front"),
                    "extra_actors": explicit_stage.get("extra_actors", []),
                    "extra_action": explicit_stage.get("extra_action", "idle"),
                    "props": explicit_stage.get("props", []),
                    "creature": explicit_stage.get("creature", ""),
                    "creature_action": explicit_stage.get("creature_action", ""),
                    "head_badge": explicit_stage.get("head_badge", ""),
                    "vfx": explicit_stage.get("vfx", ""),
                    "face_target": explicit_stage.get("face_target", ""),
                }
            else:
                merged_stage = self._infer_stage(sc_copy, prev_action=prev_action, prev_shot=prev_shot)

            sc_copy["stage"] = merged_stage
            prev_action = merged_stage.get("action")
            prev_shot = merged_stage.get("camera_shot")

            print(
                f"   🎯 Adegan {sc_copy.get('scene_id')}: env={merged_stage['environment']} | "
                f"act={merged_stage['action']} | shot={merged_stage['camera_shot']}"
                + (f" | creature={merged_stage['creature']}" if merged_stage.get("creature") else "")
            )
            enhanced_scenes.append(sc_copy)

        print("✅ Arahan panggung 3D selesai disusun.")
        return enhanced_scenes
