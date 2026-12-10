import asyncio, bleak
from enum import Enum

DEVICE_ID = "ear pho nes(BLE)"
ProgramInputs = Enum("ProgramInputs", ["EXIT", "LIST", "CONNECT", "DISCONNECT"])
ProgramOutputs = Enum("ProgramOutputs", ["INPUT", "DEVICE_LIST", "CONNECTED", "DISCONNECTED", "ERROR"])

running = True
input_queue = asyncio.Queue()
output_queue = asyncio.Queue()
connections: list[asyncio.Task] = []
discovered_devices: dict[str, bleak.backends.device.BLEDevice] = {}


async def list_devices(limit: int = 20):
    print("start list")

    def on_discovered(device: bleak.backends.device.BLEDevice, _):
        if device.address not in discovered_devices:
            print(device, _)
            #print("DISCOVERED")
            output_queue.put_nowait((ProgramOutputs.DEVICE_LIST, device))
            discovered_devices[device.address] = device
    
    try:
        async with bleak.BleakScanner(on_discovered):
            await asyncio.sleep(limit)
            print("DONE LIST")
    except bleak.BleakError as e:
        output_queue.put_nowait((ProgramOutputs.ERROR, e))


async def scan(ready=False, max_attempts = 5):
    print("Start scan")
    target = None
    start_dur = 5 if ready else 15

    for i in range(max_attempts):
        devices = await bleak.BleakScanner.discover(timeout = start_dur + i*5) 
        devices.sort(key = lambda x: x.address)
        for d in devices:
            print(d)
            if d.name and DEVICE_ID in d.name:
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
            output_queue.put_nowait((ProgramOutputs.ERROR, e))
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
        user_input = (await asyncio.to_thread(input, "\nEnter inputs: ")).lower()
        print(user_input)
        match user_input:
            case "exit":
                input_queue.put_nowait(ProgramInputs.EXIT)
            case "list":
                input_queue.put_nowait(ProgramInputs.LIST)
            case "connect":
                input_queue.put_nowait(ProgramInputs.CONNECT)
            case _:
                print("invalid input")

async def process_inputs():
    global running # global else will silently fail to run task
    while running:
        item = await input_queue.get()
        print(item)
        match item:
            case ProgramInputs.EXIT:
                print("Exiting")
                running = False
                for i, t in enumerate(asyncio.all_tasks()):
                    print("cancelling task", i)
                    t.cancel()
            case ProgramInputs.LIST:
                task = asyncio.create_task(list_devices())
            case ProgramInputs.CONNECT:
                task = asyncio.create_task(controller_connection())
                connections.append(task)



async def main():
    print("init\n")
    #controller_task = asyncio.create_task(controller_connection())
    input_task = asyncio.create_task(input_loop())
    process_task = asyncio.create_task(process_inputs())
    
    #await controller_task
    await input_task
    await process_task
    print("end of main")

try:
    asyncio.run(main())
except asyncio.CancelledError:
    print("FINISHED")
#print("quit")