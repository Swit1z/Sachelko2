import asyncio, json
from rustplus import RustSocket, ServerDetails
from rustplus.identification import RelayEndpoint

sp = json.load(open("server_pair.json", encoding="utf-8"))
tok = json.load(open("rustplus.config.json", encoding="utf-8"))["rustplus_auth_token"]

async def main():
    s = RustSocket(ServerDetails(RelayEndpoint(sp["id"], tok), int(sp["playerId"]), int(sp["playerToken"])))
    await s.connect()
    print("INFO:", await s.get_info())
    await s.disconnect()

asyncio.run(main())
