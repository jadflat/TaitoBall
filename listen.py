import serial,sys,time,serial.tools.list_ports as lp
end=time.time()+float(sys.argv[1]); s=None; last=None
while time.time()<end:
    try:
        if not s:
            P=[p for p in lp.comports() if p.vid==0x1209 and p.pid==2]
            if not P: time.sleep(.3); continue
            s=serial.Serial(P[0].device,115200,timeout=.3); print('port',P[0].device,flush=True)
        l=s.readline().decode(errors='replace').strip()
        if l and l!=last: print('%.1f'%(end-time.time()),l,flush=True); last=l
    except Exception as e: print('lost',flush=True); s=None; time.sleep(.5)
