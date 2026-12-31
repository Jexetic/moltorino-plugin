# mock Streamer.bot: scripted timeline with short times
import asyncio, json, datetime, websockets, sys
got=[]
snooze={'n':3}
def iso(s): return (datetime.datetime.utcnow()+datetime.timedelta(seconds=s)).strftime('%Y-%m-%dT%H:%M:%S.%f')+'0Z'
async def h(ws,*_):
    await ws.send(json.dumps({"request":"Hello","info":{}}))
    async def rx():
        async for m in ws:
            r=json.loads(m); print('rx',r,flush=True)
            if r['request']=='DoAction': await ws.send(json.dumps({"event":{"source":"General","type":"Custom"},"data":{"data":json.dumps({"sbfeed":"AdSchedule","snoozeCount":snooze['n']})}}))
    t=asyncio.create_task(rx())
    up=lambda m,s:ws.send(json.dumps({"sbfeed":"UpcomingAd","adLength":8,"minutes":m,"snoozesLeft":snooze['n'],"nextAdAt":iso(s)}))
    tr=lambda k,l,p,g,e,**x:ws.send(json.dumps({"event":{"source":"Twitch","type":"HypeTrain"+k},"data":{"level":l,"progress":p,"goal":g,"expires_at":iso(e).replace('0Z','123Z')}}))
    await asyncio.sleep(3)
    await up(5,300); await tr("Start",1,400,1600,300); await asyncio.sleep(3)
    await tr("Update",1,1200,1600,297); await asyncio.sleep(3)
    await tr("LevelUp",2,100,1800,300); await tr("Update",2,100,1800,300); await asyncio.sleep(3)
    await ws.send(json.dumps({"sbfeed":"AdRun","adLength":4,"adScheduled":True})); await asyncio.sleep(3)
    await ws.send(json.dumps({"event":{"source":"Twitch","type":"HypeTrainEnd"},"data":{"level":2}})); await asyncio.sleep(3)
    print('done',flush=True); await t
async def main():
    async with websockets.serve(h,'127.0.0.1',8080): await asyncio.Future()
asyncio.run(main())
