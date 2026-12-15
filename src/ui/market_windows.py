"""Native market and account panels built with Bellwater's existing enamel skin."""
from layouts import group,panel,label,inset,control,entry,cell,img,node,GOLD,window_heading
def window(key,title,children):
    heading = (window_heading(title,720) if key in {'sale_board','item_service','familiar_service'}
               else label('heading',48,14,617,35,title,23,'title',GOLD))
    return group(key,152,125,720,482,panel('frame',0,0,720,482,53),
                 heading,*children,drag=[16,8,704,62])
def buttons(buttons,y=416,caption_size=11):
    width=min(126,646//len(buttons)-6)
    return [control('btn_'+k,36+i*(width+6),y,width,37,text,caption_size=caption_size) for i,(k,text) in enumerate(buttons)]
def txt(id,x,y,w,text=''):return label(id,x,y,w,26,text,14)
def art(id,key,x,y,size):return node('image',id,x,y,size,size,texture=f'ui/market/{key}.ktx2',uv=[0,0,256,256])
def service_result(nursery):
    target_x, target_y = (62,133) if nursery else (52,165)
    result_x, result_y = 266, target_y
    icon = 'market/wick-otter' if nursery else 'ferry/copper-ferrule'
    input_icon = 'market/wick-egg' if nursery else 'ferry/copper-ferrule'

    def stamp(name,asset,x,y,size):
        return node('image',name,x,y,size,size,texture=f'ui/icons/{asset}.ktx2',uv=[0,0,32,32],hidden=True)

    parts = [cell('a_result',result_x,result_y,0), txt('',result_x-2,result_y-30,78,'Result'),
             dict(img('focus',target_x,target_y,44,44,id='img_upgrade'),hidden=True),
             dict(img('focus',result_x,result_y,44,44,id='img_result'),hidden=True)]
    for half in range(2):
        parts.append(node('image',f'img_cover_0{half+1}',result_x,result_y+22*half,44,22,
                          texture=f'ui/icons/{input_icon}.ktx2',uv=[0,16*half,32,16*(half+1)],hidden=True))
    for i in range(19):
        # The restored stamp rises and opens. A failed proof sinks back into the setting.
        parts.append(stamp(f'img_s_load_{i}',icon,result_x+18-i,result_y+36-2*i,8+2*i))
        parts.append(stamp(f'img_f_load_{i}',input_icon,result_x+i,result_y+2*i,44-2*i))
    for key,caption,x in [('start','Start',50),('stop','Stop',162)]:
        parts.append(dict(control('btn_'+key,x,376,100,31,caption),hidden=True))
    if not nursery:
        parts.extend([dict(entry('edit_name',50,246,216),hidden=True),
                      dict(txt('str_label',50,217,216),hidden=True),
                      dict(txt('txt_final_name',50,278,202),hidden=True),
                      stamp('img_final_0',input_icon,264,273,35),stamp('img_final_1',icon,264,273,35)])
    return parts

def windows():
    out={}
    def add(key,title,content):out[key]=window(key,title,content)
    columns=[(49,158,'Trader'),(213,310,'Notice'),(537,130,'Price')]
    grid=[inset(32,102,656,224)]
    for col,(x,width,heading) in enumerate(columns):
        for row in range(6):
            grid.append(txt(f'text_{6*col+row:02}',x,136+row*30,width))
    for kind,title in [('buy','Wanted'),('sell','For sale')]:
        grid.append(dict(node('image','img_title_'+kind,48,70,244,29,
                              [txt('',10,1,222,title)],texture='ui/skin/enamel.ktx2',
                              uv=img('header_band',0,0)['uv']),hidden=kind=='sell'))
        headings=[txt('',x,0,width,heading) for x,width,heading in columns]
        grid.append(node('image','img_head_'+kind,0,106,688,26,headings,
                         texture='ui/skin/enamel.ktx2',uv=img('header_band',0,0)['uv'],hidden=kind=='sell'))
    grid.append(txt('string_page',537,361,130))
    add('sale_board','Quay notices',grid+buttons([('page_up','Previous'),('page_down','Next'),('refresh','Refresh')],355,14)+buttons([('register','Post'),('remove','Withdraw'),('whisper','Whisper'),('trade','Trade'),('exit','Close')],caption_size=14))
    add('sale_board_edit','Post a quay notice',[txt('',45,87,160,'Heading'),entry('edit_title',203,81,428),txt('',45,146,160,'Price'),entry('edit_price',203,139,200),txt('',45,205,160,'Details'),entry('edit_memo',203,197,428)]+buttons([('ok','Post'),('cancel','Cancel')]))
    add('sale_board_select','Quay noticeboard',buttons([('buy','Wanted'),('sell','For sale'),('close','Close')],165))
    add('sale_board_memo','Notice details',[inset(34,90,648,273),txt('text_memo',50,109,610)]+buttons([('prev','Previous'),('next','Next'),('close','Close')]))
    def page(name,children,hidden=True):return group(name,33,77,650,308,*children,hidden=hidden)
    start=page('base_start',[txt('text_intro',18,18,612,'Choose a travel seal operation.')]+buttons([('seal','Seal'),('unseal','Release'),('close','Close')],200),False)
    def slots(key):
        return page(key,[control(f'btn_slot_{i}',12+(i%2)*313,3+i//2*34,303,31,str(i+1)) for i in range(16)]+buttons([('ok','Choose'),('cancel','Cancel'),('close','Close')],278))
    add('char_seal','Travel seals',[start,slots('base_pick'),page('base_code',[txt('',18,15,420,'Seal code'),entry('edit_code',18,53,320,True)]+buttons([('confirm','Confirm')],224)),slots('base_release')])
    add('char_seal_items','Place the travel seal',[cell('area_input',58,101),txt('text_money',123,108,420)]+buttons([('ok','Continue'),('cancel','Cancel'),('close','Close')]))
    add('char_seal_info','Sealed traveller',[inset(38,83,640,280),txt('text_name',56,109,405),txt('text_level',56,151,405),txt('text_class',56,191,405)]+buttons([('close','Close')]))
    for index in range(32):
        x, y = 293 + index%8*45, 157 + index//8*45
        out['char_seal_items']['children'].extend([
            cell(f'seal_bag_{index}',x,y,'bag',40),label(f'seal_count_{index}',x,y+19,37,17,'',10,align='right')])
    for index in range(10):
        x, y = 421 + index%5*46, 159 + index//5*48
        out['char_seal_info']['children'].append(cell(f'worn_{index}',x,y,'worn',42))
    select=[]
    for i in range(3):
        select.append(node('button',f'btn_card_{i}',53+i*184,62,150,150,[art('','tide',0,0,150)],mode='push'))
    select.append(txt('str_hint',52,244,530,'Choose a card, then continue.'))
    result=[art('img_card','lantern',28,20,205),img('header_band',252,20,368,35,id='img_card_frame'),
            txt('str_title',264,25,346)]
    result += [txt(f'str_line_{i}',264,64+22*i,352) for i in range(8)]
    result += [img('emblem.lunar',264+i*23,253,20,20,id=f'img_star_{i}') for i in range(8)]
    result.append(label('',28,250,205,26,'Continue to accept.',14,color=GOLD,align='centre'))
    turn=[txt('str_greeting',28,0,600),art('img_card_flying','tide',218,65,193),
          label('',116,273,400,26,'Continue to read your fortune.',14,color=GOLD,align='centre')]
    add('fortune','The water’s fortune',[page('base_pick',select,False),page('base_card',turn),page('base_result',result),
        node('image','img_light',0,0,128,128,texture='fx/starter/mage/bloom.ktx2',uv=[0,0,128,128],hidden=True)]+buttons([('ok','Continue')]))
    add('form_choice','Read the riverform',[node('list','list_group',48,95,195,228,font={'role':'ui','size':13}),node('list','list_form',263,95,408,228,font={'role':'ui','size':13})]+buttons([('ok','Take form'),('close','Close')]))
    add('preview','Quay wardrobe',[inset(32,79,348,292),node('area','area_model',40,87,332,277,area_kind=0),cell('entry_0',410,126),txt('entry_name_0',471,126,196),txt('entry_text_0',411,184,261),txt('text_page',420,295,237),control('btn_subtab_0',407,77,181,35,'Ferry outfits')]+buttons([('left','Turn left'),('right','Turn right'),('reset','Reset'),('store','Store'),('prev','Previous'),('next','Next'),('close','Close')]))
    tabstrip = [control('btn_tab_0',34,18,177,33,'Ferry wardrobe','tab',True),
                img('separator',219,19,6,30,id='tab_end'),control('btn_close',619,17,72,32,'Close')]
    out['preview_tabs'] = group('preview_tabs',0,0,720,56,*tabstrip)
    add('showcase','From the quay',[cell('area_icon',315,101,size=88),txt('str_name',194,218,322)])
    for key,title in [('stall_setup','Set out your goods'),('stall_buy','Boatside stall'),('mall','Quay counter')]:
        cells=[cell(f'wares_{i}',56+(i%4)*58,148+i//4*57,'mall' if key=='mall' else 'stall') for i in range(8)]
        cells+=[cell(f'bag_{i}',352+(i%8)*37,147+i//8*38,size=35) for i in range(32)]
        cells+=[txt(f'n_{i}',57+(i%4)*58,171+i//4*57,35) for i in range(8)]
        if key=='stall_setup':
            cells.extend([txt('text_title',55,83,211,'Stall name'),entry('edit_title',280,77,360)])
        if key=='mall':cells.extend([txt('text_balance',47,74,360),txt('string_page',363,348,222)])
        cells.append(txt('text_money',350,116 if key=='stall_setup' else 105,306))
        if key!='stall_setup':cells.append(txt('text_title',55,104,280))
        if key=='stall_setup':
            actions=buttons([('ok','Open stall'),('cancel','Cancel')])
        elif key=='stall_buy':
            cells.append(txt('buy_hint',55,348,590,'Right-click an offer to buy.'))
            actions=buttons([('close','Close')])
            actions.append(dict(control('btn_ok',36,416,126,37,'Done'),hidden=True))
        else:
            cells.append(txt('buy_hint',55,288,590,'Right-click an offer to see its price and buy.'))
            actions=buttons([('page_down','Previous'),('page_up','Next'),('close','Close')])
        add(key,title,cells+actions)
    for key,target,hint in [('stall_price','price','Price per item'),('stall_count','count','Quantity'),('stall_advert','advert','Stall announcement')]:
        add(key,hint,[txt('text_prompt',53,105,550,hint),entry('edit_'+target,52,154,436)]+buttons([('ok','Accept'),('cancel','Cancel')]))
    add('stall_confirm','Confirm sale',[txt('text_message',56,112,605)]+buttons([('ok','Confirm'),('cancel','Cancel')]))
    stock=[cell(f'a_slot_{i}',344+(i%8)*40,136+i//8*40,size=37) for i in range(32)]
    stock+=[txt(f's_count_{i}',346+(i%8)*40,153+i//8*40,31) for i in range(32)]
    add('familiar_service','Reed nursery',stock+[txt('',45,103,120,'Egg or harness'),cell('egg',62,133,'service'),
        txt('',149,103,108,'Supply'),cell('nursery_supply',169,133,'service'),entry('edit_name',48,238,255),txt('text_gold',50,88,230),txt('str_label',50,204,230,'Name'),txt('txt_final_name',50,287,242),
        *[dict(node('image',f'img_final_{i}',262,279,38,38,texture='ui/icons/market/'+asset+'.ktx2',uv=[0,0,32,32]),hidden=True)
          for i,asset in enumerate(('wick-egg','wick-otter'))],txt('text_prompt',50,320,580),txt('text_prompt_sub',50,351,580)]+buttons([('ok','Apply'),('cancel','Cancel'),('review','Inspect'),('conversation','Talk'),('close','Close')],caption_size=14))
    add('item_service','Temper a ferry tool',stock+[
        txt('text_gold',50,88,230),txt('',50,131,103,'Tool'),cell('target_0',52,165,'service'),
        txt('',163,131,130,'Ferrule'),cell('ferrule_0',165,165,'service'),
        txt('text_prompt',50,316,605),txt('text_prompt_sub',50,348,605)
    ]+buttons([('ok','Temper'),('cancel','Cancel'),('review','Preview'),('conversation','Talk'),('close','Close')],caption_size=14))
    for key in ('familiar_service','item_service'):
        out[key]['children'].extend(service_result(key=='familiar_service'))
    return out
