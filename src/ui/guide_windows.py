"""Field journal, service handbook, command browser and harbour notices."""
from layouts import control as compact_button
from layouts import GOLD, bar, cell, window_button as control, window_heading, window_label, entry, group, img, inset, label, node, panel, scroll


def multiline(key, x, y, w, h, caption=""):
    return dict(label(key, x, y, w, h, caption, 14), single_line=False, valign="top")


def sheet(key, title, w, h, children, **style):
    return group(key, 0, 0, w, h, panel("frame", 0, 0, w, h, 45),
                 window_heading(title,w),
                 *children, **style)


def handbook():
    page = group("grp_page", 0, 60, 590, 540,
                 label("txt_title", 31, 6, 510, 42, "", 18, "title", GOLD),
                 inset(26, 59, 535, 366), multiline("area_body", 43, 76, 467, 329),
                 scroll("scroll", 528, 74, 18, 334, True),
                 control("btn_list", 29, 453, 134, 35, "Contents"),
                 control("btn_return", 176, 453, 198, 35, "Back to counter"),
                 control("btn_close", 428, 453, 132, 35, "Close"))
    rows = []
    for index in range(16):
        x, y = 31 + 268*(index//8), 73 + 42*(index%8)
        rows.append(control(f"btn_row_{index}", x, y, 257, 36, ""))
        rows.append(window_label(f"txt_row_{index}", x+11, y+2, 235, 31, ""))
    listing = group("grp_list", 0, 60, 590, 540,
                    label("txt_heading", 31, 6, 510, 42, "Contents", 18, "title", GOLD), *rows,
                    control("btn_prev", 31, 453, 127, 35, "Previous"),
                    control("btn_next", 170, 453, 127, 35, "Next"),
                    control("btn_close", 428, 453, 132, 35, "Close"), hidden=True)
    return sheet("help", "Counter handbook", 590, 615, [page, listing], styles=["hide_on_move"])


def track_button():
    # NQP-048 copies this control next to each quest. The pressed face
    # carries a brass check drawn in the button's local coordinates.
    toggle = compact_button("btn_check", 0, 0, 17, 17, "", toggle=True)
    toggle["tooltip"] = {"literal": "Track this contract"}
    tick = [(3,8),(4,9),(5,10),(6,11),(7,10),(8,9),(9,8),(10,7),(11,6),(12,5)]
    toggle["children"][1]["children"] = [img("primary.normal", x, y, 2, 2) for x,y in tick]
    return group("check_button", 0, 0, 17, 17, toggle)


def journal():
    quests = group("grp_quests", 29, 126, 631, 310, inset(0, 0, 625, 264),
                   node("tree", "tree_list", 12, 10, 564, 243, [
                       node("tree_node", "template", 0, 0, 564, 23, [
                           dict(compact_button("expand", 0, 0, 23, 23, "+"), role=0),
                           dict(compact_button("collapse", 0, 0, 23, 23, "−"), role=1)],
                            hidden=True)]),
                   scroll("scroll", 595, 10, 18, 237, True),
                   label("txt_quest_count", 13, 274, 132, 29, ""),
                   label("contract_hint", 164, 274, 451, 29,
                         "Double-click a title for maps. Tick the box to track it.", color=GOLD),
                   dict(label("txt_default", 14, 4, 540, 24, ""), hidden=True))
    # NQP-048 opens the giver on Map and the contract on its title.
    # Keep a caption node for the runtime title. btn_up advances a page.
    guide = group("grp_guide", 29, 126, 631, 310,
                  entry("edit_level", 11, 11, 83),
                  control("btn_check", 106, 11, 156, 36, "Find contracts"),
                  label("hint", 283, 11, 330, 36, "Map shows where to start.", color=GOLD),
                  inset(0, 57, 621, 196),
                  control("btn_title0", 18, 71, 255, 40, "Contract"),
                  label("text_lvexp_0", 293, 72, 192, 38, "", 12, color=GOLD),
                  control("btn_select_0", 501, 71, 101, 40, "Map"),
                  multiline("text_guide0", 23, 126, 575, 111),
                  control("btn_down", 11, 270, 112, 35, "Previous"),
                  label("text_page", 130, 270, 83, 35, "", align="centre"),
                  control("btn_up", 220, 270, 112, 35, "Next"), hidden=True)
    # NQP-048 shows the children of a topic or the page itself. The
    # body can use the menu width, leaving a clear row for Contents.
    help_tab = group("grp_help", 29, 126, 631, 310, inset(0, 0, 621, 304),
                     node("tree", "tree_help", 15, 12, 203, 236),
                     multiline("txt_help", 23, 13, 575, 239), entry("edit_find", 14, 251, 204),
                     label("txt_back", 235, 261, 137, 32, "‹ Contents", 14, color=GOLD, align="centre"), hidden=True)
    body = [control("btn_tab_"+key, 29+i*157, 72, 147, 34, title, "tab", True)
            for i, (key, title) in enumerate((("quests", "Contracts"), ("guide", "By level"), ("help", "Field guide")))]
    return sheet("helper", "Traveller’s journal", 683, 560, body+[quests, guide, help_tab,
                 dict(img("portrait", 36, 454, 65, 66, id="img_portrait"), hidden=True),
                 multiline("txt_talk", 115, 453, 394, 74), control("btn_close", 530, 476, 114, 35, "Close")])


def exit_button(key, x, y, width, height, caption):
    button = control(key, x, y, width, height, caption)
    button["children"][-1]["text"] = "guide.exit." + caption
    return button


def exit_menu():
    actions = (("btn_option", "options"), ("btn_chr", "characters"),
               ("btn_exit", "logout"), ("btn_cancel", "cancel"))
    buttons = [exit_button(key, 28, 65 + 47*i, 258, 37, caption)
               for i, (key, caption) in enumerate(actions)]
    menu = sheet("exit_menu", "", 314, 269, buttons)
    next(child for child in menu["children"] if child["id"] == "heading")["text"] = "guide.exit.title"
    return menu


def windows():
    browser = sheet("command_list", "Command book", 510, 434, [
        label("", 29, 64, 153, 28, "Category", 14, "title", GOLD),
        label("", 211, 64, 256, 28, "Command", 14, "title", GOLD),
        inset(23, 99, 162, 250), inset(198, 99, 284, 250),
        node("list", "list_categories", 34, 108, 140, 229, font={"role":"ui","size":14}),
        node("list", "list_commands", 210, 108, 260, 229, font={"role":"ui","size":14}),
        control("btn_close", 359, 368, 120, 36, "Close")], styles=["dock_right"])
    prompt = sheet("command_prompt", "Command argument", 419, 221, [
        label("txt_command", 29, 65, 355, 28, ""), entry("edit_arg", 29, 100, 357),
        control("btn_ok", 141, 157, 110, 35, "Send"), control("btn_cancel", 264, 157, 123, 35, "Cancel")])
    notice = sheet("notice", "Harbour notice", 428, 432, [
        inset(24, 73, 378, 172), multiline("txt_notice", 39, 85, 318, 145),
        scroll("scroll", 371, 85, 18, 145, True),
        label("txt_event_heading", 34, 254, 358, 33, "At the landing", 16, "title", GOLD),
        multiline("txt_event", 35, 294, 353, 65), dict(multiline("txt_tip", 35, 294, 353, 65), hidden=True),
        control("btn_close", 278, 371, 114, 36, "Close")])
    end = group("end_screen", 0, 0, 1024, 768,
                node("image", "img_farewell", 0, 0, 1024, 768, texture="ui/skin/bellwater.ktx2", uv=[0,0,1024,768]),
                img("seal",476,595))
    result = [handbook(), journal(), browser, prompt, notice, end, exit_menu()]
    return {tree["id"]:tree for tree in result} | taskbars() | {"twinlight.check":track_button()}


def taskbars():
    actions = (("Character","U"), ("Inventory","I"), ("Skills","K"), ("Journal","J"),
               ("Map","M"), ("Party","P"), ("Options","O"))

    def shortcut(i, title, key):
        faces = [node("image", "", 0, 0, 34, 40, role=face, texture="ui/twinlight/medallions.ktx2",
                      uv=[40*i, 40*face, 40*i+40, 40*face+40]) for face in range(4)]
        return node("button", f"btn_{i:02d}", 6+39*i, 5, 34, 40, faces, mode="push",
                    tooltip={"literal": f"{title}  [{key}]"})

    secondary = group("base_head", 0, 0, 427, 94,
                      label("", 21, 7, 245, 29, "Travel desk", 13, "title", GOLD),
                      control("btn_atlas", 9, 46, 96, 34, "Vale atlas"),
                      control("btn_pack", 111, 46, 105, 34, "Travel pack"),
                      control("btn_character", 222, 46, 106, 34, "Character"),
                      exit_button("btn_leave", 334, 46, 82, 34, "open"))
    variants = []
    for i in range(2):
        # HUD-031 keeps the right-hand block at the screen edge. Leave the
        # same amount of space on the left to centre XP under the hotkeys.
        variants.append(group(f"base_task0{i}", 0, 0, 1024, 70,
                              group("base_right", 744, 6, 280, 50,
                                    *[shortcut(n, *pair) for n, pair in enumerate(actions)]),
                              img("header_band", 280, 56, 464, 14, id="img_bg"),
                              bar("progress_exp", 280, 56, 464, 14, "experience"),
                              label("str_exp", 455, 55, 114, 15, "", 10, align="centre"),
                              label("str_usernotice", 8, 0, 736, 9, "", 9),
                              dict(compact_button("btn_change", 250, 50, 23, 18, ""), hidden=True)))
    # HLP-001 still expects these handles for the keyboard-only travel desk.
    desk = group("base_menu", 0, 12, 40, 40, compact_button("btn_menu", 0, 0, 40, 40, ""), hidden=True)
    return {"task_bar":group("task_bar", 0, 698, 1024, 70, *variants, desk),
            "task_bar_sub":group("task_bar_sub", 18, 430, 427, 94,
                                 panel("", 0, 0, 427, 94), img("header_band", 8, 8, 411, 27, id="img_head_strip"),
                                 secondary, styles=["hide_on_move"])}
