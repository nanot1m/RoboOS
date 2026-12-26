"""Authenticated LAN discovery. No account or network names on the wire."""
import hmac
import socket
import time

PORT=43823

def valid(key,packet):
    return (len(packet)==52 and packet[:4]==b'RBQ1' and
            hmac.compare_digest(packet[20:],hmac.digest(key,packet[:20],'sha256')))

def response(key,packet,address):
    body=b'RBA1'+packet[4:20]+socket.inet_aton(address)
    return body+hmac.digest(key,body,'sha256')

def serve(key,info):
    while True:
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                sock.bind(('',PORT))
                info['discoveryReady']=True
                while True:
                    packet,peer=sock.recvfrom(128)
                    if not valid(key,packet):continue
                    info["discoveryRequests"]=info.get("discoveryRequests",0)+1
                    try:
                        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as route:
                            route.connect(peer)
                            address=route.getsockname()[0]
                        sock.sendto(response(key,packet,address),peer)
                    except OSError:continue
        except OSError:
            info['discoveryReady']=False
            time.sleep(10)
