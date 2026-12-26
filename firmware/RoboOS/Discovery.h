#pragma once
#include <WiFiUdp.h>
#include <ESPmDNS.h>
#if __has_include("MacName.h")
#include "MacName.h"
#endif
#include <mbedtls/md.h>
#include <esp_random.h>

namespace Discovery {
constexpr int port=43823;
bool signPacket(const uint8_t *data,size_t length,uint8_t *out){
 uint8_t key[32];
 for(int i=0;i<32;++i){
  char pair[]={ROBO_KEY[2*i],ROBO_KEY[2*i+1],0};
  key[i]=strtoul(pair,nullptr,16);
 }
 auto info=mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
 return info && !mbedtls_md_hmac(info,key,sizeof key,data,length,out);
}
// A fresh challenge per lookup. Only TLS establishes the actual session.
String lookup(int &method){
 method=0;
 WiFiUDP udp;
 if(!udp.begin(port))return "";
 uint8_t request[52]={'R','B','Q','1'};
 esp_fill_random(request+4,16);
 if(!signPacket(request,20,request+20))return "";
 for(int round=0;round<2;++round){
  if(!udp.beginPacket(round?IPAddress(255,255,255,255):WiFi.broadcastIP(),port))break;
  udp.write(request,sizeof request);
  udp.endPacket();
  uint32_t start=millis();
  while(millis()-start<550){
   delay(10);
   int len=udp.parsePacket();
   if(len<=0)continue;
   uint8_t reply[56],tag[32];
   int count=udp.read(reply,sizeof reply);
   IPAddress src=udp.remoteIP();
   udp.clear();
   if(len!=56||count!=56||memcmp(reply,"RBA1",4)||memcmp(reply+4,request+4,16))continue;
   if(!signPacket(reply,24,tag)||memcmp(tag,reply+24,32))continue;
   if(IPAddress(reply+20)==src){method=1;return src.toString();}
  }
 }
 udp.stop();
#ifdef ROBO_MAC_HOST
 static bool ready=false;
 if(!ready)ready=MDNS.begin("roboos-device");
 if(ready){
  IPAddress addr=MDNS.queryHost(ROBO_MAC_HOST,2500);
  if(addr!=IPAddress(0,0,0,0)&&addr!=IPAddress(255,255,255,255)){
   method=2;return addr.toString();
  }
 }
#endif
 return "";
}
}
