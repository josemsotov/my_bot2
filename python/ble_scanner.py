import asyncio
from bleak import BleakScanner

async def main():
    print("Scanning for BLE devices for 10 seconds...")
    try:
        devices = await BleakScanner.discover(timeout=10.0)
        if not devices:
            print("-------------------")
            print("-> No devices found.")
            print("-------------------")
        else:
            print("--- Found devices ---")
            for device in devices:
                print(f"  - Address: {device.address}, Name: {device.name}")
            print("-------------------")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    # This helps with a common issue on Windows where the event loop policy is not set
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
