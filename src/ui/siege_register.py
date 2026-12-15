"""The national standings and the public side of the castle register."""
from layouts import group, panel, label, control, img, inset, scroll, node, GOLD
from market_windows import window


def nation_marks(x,y,size=31):
    return [dict(img('emblem.'+nation,x,y,size,size,id=f'nation_image_{i}'),hidden=True)
            for i,nation in enumerate(('lunar','solar'),1)]


def mark_heading(layout):
    """Put the two alternative nation seals in a reserved part of the title bar."""
    title, = (c for c in layout['children'] if c['id']=='heading')
    x = layout['rect'][2]-layout['rect'][0]-76
    y = (title['rect'][1]+title['rect'][3]-31)//2
    title['rect'][2] = x-10
    layout['children'].extend(nation_marks(x,y))
    return layout


def standings():
    children=[panel('frame',0,0,954,588,50),label('heading',46,12,804,34,'The Sill register',22,'title',GOLD),
              control('btn_close',786,539,124,34,'Close'),*nation_marks(860,13)]
    sections=[('rulers','Ruler',36,64,1),('candidates','Company standings',36,146,8),
              ('heroes','Last contest · national points',36,365,2),('kills','Last contest · kills',36,449,3),
              ('current','National points',487,64,8),('monthly','Monthly national points',487,294,8)]
    for key,title,x,top,count in sections:
        children.append(label('',x,top,417,26,title,15,'title',GOLD))
        cells=[inset(0,0,426,count*23+5)]
        for i in range(count):
            y=3+i*23
            cells.extend([dict(img('emblem.lunar',4,y,21,21,id=f'mark_{i}'),hidden=True),
                          label(f'id_{i}',30,y,166,22,''),label(f'clan_{i}',198,y,133,22,''),
                          label(f'work_{i}',330,y,92,22,'',align='right')])
        children.append(group(key,x,top+27,426,count*23+5,*cells))
    return group('vote_board',35,90,954,588,*children,drag=[16,8,930,48],styles=['always_on_top'])


def register_windows():
    def button(key,x,text,y=415,width=135):
        return control('btn_'+key,x,y,width,36,text)
    guard=window('castle_guard','The siege register',[
        button('request',52,'Applicants',120,280),button('schedule',365,'Schedule',120,280),
        dict(button('sudden',52,'Request an assault',190,280),hidden=True),button('close',510,'Close')])
    guard['styles']=['hides_others','hide_on_move']
    out={'castle_guard':guard}
    out['war_timer'] = group('war_timer',0,0,208,34,panel('frame',0,0,208,34),
                             *nation_marks(15,5,24),
                             label('str_note',45,4,80,26,'The Weir',13),
                             label('str_time',128,4,64,26,'',15,'title',GOLD,align='right'),
                             styles=['keep_on_hide_all'])
    for key,title in [('siege_applicants','Applicant companies'),('siege_defenders','Defending companies'),
                      ('siege_schedule','Siege schedule')]:
        schedule=key=='siege_schedule'
        columns=(('warfare','Event'),('day','Day'),('time','Time')) if schedule else (
            ('nation','Nation'),('number','Members'),('knights','Company'))
        children=[inset(38,105,640,222)]
        for (control_name,caption),(x,w) in zip(columns,[(48,184),(252,125),(388,251)]):
            children.append(label('',x,77,w,25,caption,14,'title',GOLD))
            children.append(node('list','list_'+control_name,x,112,w,208,font={'role':'ui','size':15}))
        children.append(scroll('scrollbar',650,110,18,210,True))
        if key=='siege_applicants':
            for i,(field,caption) in enumerate([('applicationcount','Applicants'),('challengercount','Challengers'),
                                                ('money','Fee'),('date','Registration')]):
                x=(45,148,272,342)[i]
                children.extend([label('',x,338,(100,118,64,320)[i],21,caption,12,'title',GOLD),
                                 label('text_'+field,x,361,328 if i==3 else (100,118,64)[i],25,'')])
            children.extend([button('application',44,'Apply'),dict(button('application_cancel',44,'Withdraw'),hidden=True),
                             button('castlekeep',220,'Defenders')])
        elif schedule:
            children.extend([button('ok',44,'OK'),button('refresh',220,'Refresh')])
        else:
            children.extend([button('refresh',44,'Refresh'),button('application',220,'Applicants')])
        out[key]=window(key,title,[*children,button('close',510,'Close')])
    out['confirm_box']=dict(window('confirm_box','Withdraw application',[
        label('text_msg',46,99,610,100,''),button('ok',220,'Withdraw'),button('cancel',510,'Keep application')]),
        styles=['exclusive_mouse','always_on_top'])
    for key,layout in out.items():
        if key!='war_timer':
            mark_heading(layout)
    return out
