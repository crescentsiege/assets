"""Live HUD windows bound by spec 29. Values are supplied by the world session."""
from layouts import GOLD, MUTED, bar, control, entry, group, img, inset, label, node, panel, scroll, trim


def health_layers(x, y, width, height):
    return [bar(name, x, y, width, height, "health") for name in
            ("Progress_HP_lasting", "Progress_HP_drop", "Progress_HP_slow")]


def vitals():
    location = group("group_minimap", 0, 80, 324, 35, trim("location"),
                     label("text_zoneid", 10, 3, 172, 28, "", 13),
                     label("text_position", 186, 3, 72, 28, "", 12, color=MUTED),
                     dict(control("btn_maximize", 261, 4, 57, 26, "Mini"), tooltip={"literal":"Minimap  [N]"}))
    return group("hp_bar", 0, 0, 324, 121, group("area_HPBar", 0, 0, 276, 80),
                 group("familiar_anchor", 323, 114, 1, 1, hidden=True),
                 trim("vitals", id="frame"),
                 label("text_id", 13, 2, 175, 22, "", 16, "title", GOLD),
                 label("", 193, 2, 47, 22, "Level", 12, color=MUTED),
                 label("text_level", 238, 2, 27, 22, "", 14),
                 *health_layers(41, 32, 146, 13), bar("Progress_HP", 41, 32, 146, 13, "health"),
                 bar("Progress_MSP", 41, 56, 146, 13, "mana"),
                 label("", 13, 26, 27, 24, "HP", 12), label("", 13, 50, 27, 24, "MP", 12),
                 label("Text_HP", 191, 25, 75, 25, "", 13, align="centre"),
                 label("Text_MSP", 191, 49, 75, 25, "", 13, align="centre"),
                 dict(img("header_band", 0, 0, 14, 14, id="img_mail_normal"), hidden=True),
                 dict(img("header_band", 0, 0, 14, 14, id="img_mail_on"), hidden=True), location,
                 group("war_clock_anchor", 0, 114, 1, 7))


def log_button(id, x, y, w, h, text, toggle=False):
    button = control(id, x, y, w, h, text, toggle=toggle, caption_size=10)
    # Keep the raised hover and disabled faces for feedback.
    button["children"][:2] = [trim("tab", width=w, height=h),
                              trim("chosen", width=w, height=h, role=1)]
    return button


def messages(chat):
    # Keep the two logs together above the centred hotkeys and XP gauge.
    w, h = (404 if chat else 258), 184
    base = "base_chat" if chat else "base_msgwnd"
    lock = "btn_chat_lock" if chat else "btn_msgwnd_lock"
    output = label("text0" if chat else "text_message", 24 if chat else 6, 4, w-30, h-32, "", 7.5, "chat")  # 10 px at 96 dpi
    output["font"]["bold"] = True
    output.update(single_line=False, valign="bottom")
    strip = h-24
    controls = [group("base_area", 0, 0, w, strip, img("veil", 0, 0, w, strip, id="glass")), output,
                scroll("scroll", 2 if chat else w-20, 4, 18, h-32, True),
                group(base, 0, strip, w, 24, trim("strip", width=w, id="handle")),
                img("separator", w-17 if chat else 0, 0, 17, 11, id="img_sizechange")]
    if chat:
        x = 3
        for key, caption, width in (("all", "All", 38), ("say", "Local", 49), ("shout", "Shout", 53),
                                    ("whisper", "Whisper", 59), ("nation", "Nation", 55)):
            controls.append(log_button("tab_"+key, x, strip+2, width, 20, caption, toggle=True))
            x += width+1
        controls.append(log_button("btn_filter", 265, strip+2, 48, 20, "Filter"))
    else:
        controls.append(label("activity", 9, strip, 105, 24, "Activity", 11, "ui", GOLD))
    controls.append(group("base_option", w-88, strip, 88, 24,
                          log_button(lock, 0, 2, 42, 20, "Lock", toggle=True),
                          log_button("btn_option", 43, 2, 42, 20, "View")))
    if chat:
        # HUD-108 shows the editor only on focus. Cover the channel strip while typing.
        controls.extend([node("entry", "edit0", 1, strip, w-2, 24,
                              [img("entry.normal", 0, 0, w-2, 24), label("str_Ch", 6, 0, w-14, 24, "", 11)],
                              hidden=True, max_bytes=128, font={"role": "chat", "size": 11}),
                         group("base_filter", w-230, strip-66, 223, 64, inset(0, 0, 223, 64),
                               *[control("filter_"+key, 4+72*(i%3), 4+28*(i//3), 70, 25, key.title(), toggle=True)
                                 for i,key in enumerate(("say","shout","whisper","nation","gm","system"))], hidden=True)])
    # LAY-041 scales these adjacent windows with the screen, preserving
    # the font size so larger viewports fit more history.
    return group("chat" if chat else "info_box", 0 if chat else 404, 696-h, w, h, *controls)


def field_notice(style, mark):
    name = "event_strip_" + style
    width = 294 if style == "quest" else 258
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
    # Five lines leave room for the pickup after the landmark in Reed silk.
    height = 194
    return group("event_content", 0, 0, 296, height,
                 panel("frame", 0, 0, 296, height), inset(12, 12, 250, height-24),
                 dict(label("text_content", 23, 20, 228, height-42, "", 14),
                      single_line=False, valign="top"),
                 scroll("scroll", 265, 14, 18, height-28, True))


def windows():
    target = group("target_bar", 0, 0, 344, 66, trim("target", id="frame"),
                   label("text_target", 18, 7, 308, 25, "", 14, "title", GOLD, "centre"),
                   dict(label("text_level", 295, 7, 33, 25, "", 13, align="right"), hidden=True),
                   *health_layers(18, 40, 308, 11), bar("pro_target", 18, 40, 308, 11, "health"))
    notice = group("top_notice", 0, 0, 480, 38, img("separator", 0, 32, 236, 4, id="img_left"),
                   img("separator", 236, 32, 244, 4, id="img_right"),
                   label("text_notice", 15, 2, 450, 29, "", 16, "title", GOLD, "centre"))
    buffs = group("buff_bar", 0, 0, 32, 32, img("slot.normal", 0, 0, 32, 32, id="img_bar"))
    return {"event_strip_quest": field_notice("quest", "parcel"),
            "event_strip_notice": field_notice("notice", "seal"), "event_content": event_content(),
            "hp_bar": vitals(), "target_bar": target, "buff_bar": buffs, "top_notice": notice,
            "chat": messages(True), "info_box": messages(False)}
