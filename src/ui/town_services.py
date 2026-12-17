"""Shared banking counters and smiths' repair quotes."""
from layouts import group, panel, label, inset, control, counted_cell, GOLD


def storage():
    children = [panel("frame",0,0,844,508,52),
                label("heading",48,13,644,35,"Counting house",23,"title",GOLD)]
    for title,kind,x,columns,count,offset in [("In storage","storage",34,6,24,0),
                                             ("In your pack","bag",369,8,32,32)]:
        children.extend([label("",x,77,290,30,title,16,"title",GOLD),
                         inset(x,110,columns*49+12,207)])
        for i in range(count):
            children.extend(counted_cell(f"{kind}_{i}",x+7+i%columns*49,117+i//columns*49,
                                         kind,44,offset+i))
    children.extend([control("btn_page_up",36,327,43,32,"‹"),label("string_page",80,327,203,32,"",align="centre"),
                     control("btn_page_down",282,327,43,32,"›"),label("text_weight",375,327,380,32,""),
                     label("string_wareitem_name",36,375,295,27,""),label("string_item_name",375,375,380,27,""),
                     control("btn_gold_warehouse",36,421,208,37,"Withdraw copper"),
                     control("btn_gold",375,421,208,37,"Deposit copper"),control("btn_close",682,421,118,37,"Close")])
    return group("storage",90,130,844,508,*children,drag=[16,8,825,49])


def repair_tip():
    keys = ("string_title","string_dur_max","string_dur_current","string_repairgold")
    return group("repair_tip",0,0,312,144,panel("frame",0,0,312,144,29),
                 *(label(key,22,12+i*30,272,27,"",12,color=GOLD if i==0 else 0xfff2ecdb)
                   for i,key in enumerate(keys)))


def merchant():
    from layouts import MUTED, window_button, window_heading, window_label

    width,height = 802,392
    parts = [panel("frame",0,0,width,height,46),window_heading("Roadside provisions",width)]
    for heading,hint,kind,prefix,x,columns,count,offset in [
            ("Your pack","Buy · right-click or drag","bag","bag",31,8,32,24),
            ("Stock","Drag to sell (Pella only)","shop","a_slot",461,6,24,0)]:
        # IWN-063. Keep the drop instructions above their destination grids.
        parts.extend([window_label("",x,60,columns*49-234,26,heading,color=GOLD),
                      window_label("",x+columns*49-226,60,232,26,hint,color=MUTED,align="right"),
                      inset(x,90,columns*49+10,201)])
        for i in range(count):
            parts.extend(counted_cell(f"{prefix}_{i}",x+7+i%columns*49,96+i//columns*48,kind,43,i+offset))
    parts.extend([window_button("btn_gold",34,301,79,34,"Purse"),
                  window_label("string_item_name",121,301,290,34),
                  window_label("text_weight",36,341,356,32),
                  window_button("btn_page_up",464,301,49,34,"‹"),
                  window_label("string_page",521,301,174,34,align="centre"),
                  window_button("btn_page_down",708,301,48,34,"›"),
                  window_button("btn_close",654,343,102,32,"Close")])
    return group("shop",0,0,width,height,*parts,drag=[15,8,785,45])


def exchange_windows():
    from layouts import img, window_button as control, window_heading, window_label

    children = [panel("frame",0,0,804,554,50),
                window_heading("Quay exchange",804)]
    for side, x, offset in [("my",34,32), ("other",414,44)]:
        children.extend([window_label("",x,61,120,29,"Your offer" if side=="my" else "Their offer",color=GOLD),
                         window_label("text_id_"+side,x+123,61,211,29,align="right"),
                         inset(x,93,340,109)])
        for i in range(12):
            kind = "trade_own" if side == "my" else "trade_partner"
            children.extend(counted_cell(f"{kind}_{i}",x+9+i%6*54,99+i//6*50,kind,45,offset+i))
        children.append(window_label("string_money_"+side,x,210,334,25))
    children.extend([window_label("",34,250,352,28,"Your pack",color=GOLD),inset(34,283,384,193)])
    for i in range(32):
        children.extend(counted_cell(f"bag_{i}",41+i%8*47,290+i//8*45,"bag",40,i))
    children.extend([window_label("string_money_inv",449,292,306,30),control("btn_gold",449,333,235,34,"Offer copper"),
                     control("btn_trade_my",34,489,178,37,"Confirm offer"),
                     control("btn_trade_other",415,489,179,37,"Partner ready"),
                     control("btn_close",641,489,113,37,"Close")])
    trade = group("trade",0,0,804,554,*children,drag=[15,7,786,48])
    loot = [panel("frame",0,0,352,278,49),window_heading("Ground bundle",352)]
    for i in range(8):
        loot.extend(counted_cell(f"loot_{i}",48+i%4*66,70+i//4*57,"loot",48,i))
    loot.extend([window_label("text_money",49,180,253,28),control("btn_take_all",47,220,144,34,"Take all"),
                 control("btn_close",206,220,92,34,"Close")])
    # IWN-053 stretches mins to measured text and reveals only occupied line slots.
    tooltip = group("item_info",0,0,196,39,img("entry.normal",0,0,196,39,id="mins"),
                    *(dict(window_label(f"string_{i}",8,8+i*23,180,23),hidden=True) for i in range(40)))
    return {"shop":merchant(), "trade":trade, "loot":group("loot",0,0,352,278,*loot,drag=[14,7,338,45]), "item_info":tooltip}
