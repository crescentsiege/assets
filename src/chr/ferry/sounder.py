from math import pi
from build_fits import foundation, shell, skirt_panel
from kits import Kit

KIT=Kit("Sounder's set","field",False,(49,63,102),(108,142,154),(170,189,193),(68,74,84))

def cut(body,kit):
    upper,lower=foundation(body)
    chest,*sleeves=upper
    skirt=lower[-1]
    upper.append(shell(chest,.68,.98,.016,'lining'))
    for sleeve in sleeves:
        upper.append(shell(sleeve,.12,.35,.012,'lining'))
    for p in lower:
        p.finish='leather'
    # Two side vents separate front and rear tails at the hip.
    for start in (-pi/2,pi/2):
        upper.append(skirt_panel(skirt,start+.045,start+pi-.045,.173,'coat'))
    lower.append(shell(skirt,.68,.96,.022,'belt'))
    return {'upper':upper,'lower':lower}
