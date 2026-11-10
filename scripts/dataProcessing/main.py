import asyncio, bleak


device_id = "ear pho nes"

running = True


async def scan(ready=False, max_attempts = 5):
    print("Start scan")
    target = None
    start_dur = 5 if ready else 15

    for i in range(max_attempts):
        devices = await bleak.BleakScanner.discover(timeout = start_dur + i*5) 
        devices.sort(key = lambda x: x.address)
        for d in devices:
            print(d)
            if d.name and device_id in d.name:
                target = d
        
        if target == None:
            print("Attempt", i+1)
        else: break
    return target


async def controller_connection():
    stop_event = asyncio.Event()

    def on_disconnect(device):
        print("Disconnected, from", device.name)
        stop_event.set()
        
    async def connect(device, on_disconnect):
        async with bleak.BleakClient(device, on_disconnect) as client:
            print("Connected")
            await stop_event.wait()

    while running:
        try:
            device = await scan(True)
        except bleak.BleakError as e:
            print("Bluetooth error:", e)
            await asyncio.sleep(2)
        else:
            if device:
                await connect(device, on_disconnect)
            else:
                print("Device not found")
    print("end of loop")


async def input_loop():
    print("create task inputs")
    while running:
        user_input = await asyncio.to_thread(input, "Enter inputs ")
        print(user_input)



async def main():
    print("init\n")
    controller_task = asyncio.create_task(controller_connection())
    input_task = asyncio.create_task(input_loop())

    await controller_task
    await input_task

asyncio.run(main())
print("FINISHED")