"""Live HUD windows bound by spec 29. Values are supplied by the world session."""
from layouts import GOLD, MUTED, bar, control, entry, group, img, inset, label, node, panel, scroll


def health_layers(x, y, width, height):
    return [bar(name, x, y, width, height, "health") for name in
            ("Progress_HP_lasting", "Progress_HP_drop", "Progress_HP_slow")]


def vitals():
    location = group("group_minimap", 0, 94, 324, 35, inset(0, 0, 324, 35),
                     label("text_zoneid", 10, 3, 172, 28, "", 13),
                     label("text_position", 186, 3, 72, 28, "", 12, color=MUTED),
                     control("btn_maximize", 261, 4, 57, 26, "Map"))
    return group("hp_bar", 0, 0, 324, 129, group("area_HPBar", 0, 0, 276, 94),
                 group("familiar_anchor", 323, 128, 1, 1, hidden=True),
                 panel("frame", 0, 0, 276, 94, 26),
                 label("text_id", 23, 7, 165, 22, "", 16, "title", GOLD),
                 label("", 193, 7, 47, 22, "Level", 12, color=MUTED),
                 label("text_level", 238, 7, 27, 22, "", 14),
                 *health_layers(41, 38, 146, 13), bar("Progress_HP", 41, 38, 146, 13, "health"),
                 bar("Progress_MSP", 41, 64, 146, 13, "mana"),
                 label("", 13, 32, 27, 24, "HP", 12), label("", 13, 58, 27, 24, "MP", 12),
                 label("Text_HP", 191, 31, 75, 25, "", 13, align="centre"),
                 label("Text_MSP", 191, 57, 75, 25, "", 13, align="centre"),
                 dict(img("header_band", 0, 0, 14, 14, id="img_mail_normal"), hidden=True),
                 dict(img("header_band", 0, 0, 14, 14, id="img_mail_on"), hidden=True), location,
                 group("war_clock_anchor", 0, 128, 1, 7))


def messages(chat):
    w, h = (360, 158) if chat else (280, 108)
    title = "Local chat" if chat else "Activity"
    base = "base_chat" if chat else "base_msgwnd"
    lock = "btn_chat_lock" if chat else "btn_msgwnd_lock"
    output = label("text0" if chat else "text_message", 17, 40, w-54, 62, "", 13, "chat")
    output.update(single_line=False, valign="bottom")
    controls = [panel(base, 0, 0, w, h, 26), label("", 29, 7, 124, 23, title, 15, "title", GOLD),
                group("base_area", 0, 0, w, h, inset(12, 37, w-25, 68)), output,
                scroll("scroll", w-31, 40, 18, 62, True),
                group("base_option", 0, 0, w, h,
                      control(lock, w-116, 8, 51, 21, "Lock", toggle=True),
                      control("btn_option", w-62, 8, 45, 21, "View")),
                img("separator", w-13 if chat else 0, 0, 13, 5, id="img_sizechange")]
    if chat:
        edit = entry("edit0", 12, 111, w-24)
        edit["children"][1]["id"] = "str_Ch"
        controls.extend([edit, control("btn_filter", 173, 8, 61, 21, "Filter"),
                         group("base_filter", 87, 36, 184, 64, inset(0, 0, 184, 64),
                               *[control("filter_"+key, 4+59*(i%3), 4+28*(i//3), 58, 25, key.title(), toggle=True)
                                 for i,key in enumerate(("say","shout","whisper","nation","gm","system"))], hidden=True)])
    return group("chat" if chat else "info_box", 0, 0, w, h, *controls)


def field_notice(style, mark):
    name = "event_strip_" + style
    width = 340 if style == "quest" else 258
    button = control("btn_item", 0, 0, width, 38, "")
    for face, caption in zip(button["children"], ("text_normal", "text_down", "text_on", "text_disable")):
        if style == "quest":
            text = label(caption, 43, 1, width-52, 36, "", 12)
            text["single_line"] = False
        else:
            text = label(caption, 43, 3, 206, 32, "", 14)
        face["children"] = [
            node("image", "", 10, 7, 24, 24, texture=f"ui/charter/{mark}.ktx2", uv=[0, 0, 32, 32]),
            text,
        ]
    fold = control("btn_fold", width, 0, 38, 38, "−", caption_size=16)
    unfold = control("btn_unfold", width, 0, 38, 38, "+", caption_size=16)
    return group(name, 0, 0, width+38, 38, button, dict(fold, hidden=True), dict(unfold, hidden=True))


def event_content():
    return group("event_content", 0, 0, 296, 164,
                 panel("frame", 0, 0, 296, 164), inset(12, 12, 250, 140),
                 dict(label("text_content", 23, 20, 228, 122, "", 14),
                      single_line=False, valign="top"),
                 scroll("scroll", 265, 14, 18, 136, True))


def windows():
    target = group("target_bar", 0, 0, 344, 66, panel("frame", 0, 0, 344, 66, 24),
                   label("text_target", 22, 7, 268, 25, "", 14, "title", GOLD),
                   label("text_level", 295, 7, 33, 25, "", 13, align="right"),
                   *health_layers(18, 40, 308, 11), bar("pro_target", 18, 40, 308, 11, "health"))
    notice = group("top_notice", 0, 0, 480, 38, img("separator", 0, 32, 236, 4, id="img_left"),
                   img("separator", 236, 32, 244, 4, id="img_right"),
                   label("text_notice", 15, 2, 450, 29, "", 16, "title", GOLD, "centre"))
    buffs = group("buff_bar", 0, 0, 32, 32, img("slot.normal", 0, 0, 32, 32, id="img_bar"))
    return {"event_strip_quest": field_notice("quest", "parcel"),
            "event_strip_notice": field_notice("notice", "seal"), "event_content": event_content(),
            "hp_bar": vitals(), "target_bar": target, "buff_bar": buffs, "top_notice": notice,
            "chat": messages(True), "info_box": messages(False)}
