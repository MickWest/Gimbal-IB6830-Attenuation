import sys, math, datetime
import numpy as np
sys.path.insert(0,'scripts')
from common import kml_track
t,c=kml_track("IB6830 - Incorporating Radar Positions.kml")
def brg(a,b):
    lat1,lon1=map(math.radians,a); lat2,lon2=map(math.radians,b)
    y=math.sin(lon2-lon1)*math.cos(lat2); x=math.cos(lat1)*math.sin(lat2)-math.sin(lat1)*math.cos(lat2)*math.cos(lon2-lon1)
    return (math.degrees(math.atan2(y,x))+360)%360
def dist(a,b):
    lat1,lon1=map(math.radians,a); lat2,lon2=map(math.radians,b)
    return 6371000*math.acos(min(1,math.sin(lat1)*math.sin(lat2)+math.cos(lat1)*math.cos(lat2)*math.cos(lon2-lon1)))
for i in range(len(t)-1):
    ts=datetime.datetime.utcfromtimestamp(t[i]).strftime('%H:%M:%S')
    if '16:56'<=ts<='17:03':
        a=(c[i,1],c[i,0]); b=(c[i+1,1],c[i+1,0]); dt=t[i+1]-t[i]
        print(ts, 'dt %3.0f'%dt, 'bearing %.1f'%brg(a,b), 'GS %.0f m/s'%(dist(a,b)/dt), 'alt %.0f->%.0f'%(c[i,2],c[i+1,2]))
