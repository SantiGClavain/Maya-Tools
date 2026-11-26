"""Exploratory planar model of the steering policy; not a Unity integration test."""
import math

def run(goal):
    x = z = yaw = speed = curve = pending = distance = clock = 0.0
    drive = request = 1
    traveled = 1.0
    reverses = 0
    dt = .02
    for tick in range(15000):
        remaining = math.hypot(goal[0]-x, goal[1]-z)
        if remaining <= .15:
            return 'arrived', round(clock, 1), reverses, round(remaining, 3)
        def pose(s, k):
            rearx, rearz = x - 1.5 * math.sin(yaw), z - 1.5 * math.cos(yaw)
            a = yaw+s*k
            if abs(k)<1e-5:
                return x+s*math.sin(yaw), z+s*math.cos(yaw), a
            return (rearx+(math.cos(yaw)-math.cos(a))/k+1.5*math.sin(a),
                    rearz+(math.sin(a)-math.sin(yaw))/k+1.5*math.cos(a), a)
        if tick % 10 == 0 and drive == request:
            tx = x+(goal[0]-x)*min(1,2/remaining)
            tz = z+(goal[1]-z)*min(1,2/remaining)
            ox,oz=tx-x+1.5*math.sin(yaw),tz-z+1.5*math.cos(yaw)
            wanted=max(-1/3,min(1/3,2*(ox*math.cos(yaw)-oz*math.sin(yaw))/(ox*ox+oz*oz)))
            horizon=min(3,max(.1,math.hypot(tx-x,tz-z)))
            expired=drive<0 and (traveled>=5 or distance>=10)
            best=(float('inf'),1,0)
            for direction in (1,-1):
                if direction<0 and (expired or (drive>0 and reverses>=8)):continue
                if direction!=drive and traveled<1 and not expired:continue
                for k in [i/12 for i in range(-4,5)]+[wanted]:
                    limit=min(1/3,math.pi/6/max(.01,speed))
                    k=max(-limit,min(limit,k))
                    px,pz,a=pose(direction*horizon,k)
                    dx,dz=tx-px,tz-pz
                    facing=abs(math.atan2(math.sin(math.atan2(dx,dz)-a),math.cos(math.atan2(dx,dz)-a))) if dx*dx+dz*dz>.01 else 0
                    score=math.hypot(dx,dz)+min(2.1,math.hypot(ox,oz))*facing+( .25 if direction<0 else 0)+( .3 if direction!=drive else 0)+abs(k-curve)*.1
                    if score<best[0]:best=(score,direction,k)
            if math.isinf(best[0]):return 'failed',round(clock,1),reverses,remaining
            _,request,pending=best
            if request==drive or speed<.001:curve=pending
        target=1 if drive<0 else 2
        if abs(curve)>1e-4:target=min(target,(math.pi/6)/abs(curve))
        if remaining<=max(4,speed*speed/2+.15):target=min(target,math.sqrt(max(0,remaining-.15)))
        if request!=drive:target=0
        acceleration=1 if target<speed or drive>0 else .7
        new=speed+max(-acceleration*dt,min(acceleration*dt,target-speed))
        travel=(speed+new)*.5*dt
        x,z,yaw=pose(travel*drive,curve)
        traveled+=travel
        speed=new
        if request!=drive and speed<.001:
            drive=request; curve=pending; traveled=distance=0
            if drive<0:reverses+=1
        distance+=dt; clock+=dt
    return 'timeout',round(clock,1),reverses,remaining

for goal in [(0,20),(0,1),(0,-10),(0,-2),(10,0),(2,2),(-10,10)]:
    print(goal, run(goal))
