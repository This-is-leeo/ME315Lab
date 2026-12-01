import adsk.core, os, json, traceback
def run(context=None):
    app=adsk.core.Application.get()
    with open(r'C:\Users\leeoy\Desktop\PU\Me 315\ME315Lab\results\revg_probe.json','w') as f:
        json.dump({'active':app.activeDocument.name if app.activeDocument else None,'documents':[d.name for d in app.documents]},f)
run()
