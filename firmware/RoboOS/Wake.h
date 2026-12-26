#pragma once
// Shared I2S bus. Only the main loop starts or stops the microphone.
// Each 100 ms packet starts a new ADPCM predictor, so dropped packets are harmless.
#include "Bearing.h"
namespace Wake {
Bearing bearing;
std::atomic<int> side{0};
constexpr int N=24,Bytes=BLOCK/2;
std::atomic<uint32_t> renewed{0},produced{0},consumed{0};
std::atomic<bool> duplex{false},running{false},conversation{false};
uint8_t *ring=nullptr,*batch=nullptr;
uint32_t queued=0,done=0,stopped=0;
void init(){
 ring=(uint8_t*)ps_malloc(N*Bytes);
 batch=(uint8_t*)ps_malloc(10*Bytes);
}
void disable(){renewed=0;conversation=false;}
void stop(uint32_t now){
 if(!running.exchange(false))return;
 speakerOn();
 stopped=now;
}
void push(int16_t *samples){
  uint32_t index=produced.load();
  if(index-consumed.load()<N){
   auto buf=ring+(index%N)*Bytes;
   IMA pack;
   for(int i=0;i<BLOCK;i+=2){
    int a=pack.encode(samples[i]);
    buf[i/2]=(a<<4)|pack.encode(samples[i+1]);
   }
   produced=index+1;
  }
}
void tick(uint32_t now,bool online,bool blocked,int req){
 uint32_t pulse=renewed.load();
 if(voice!=Rest||!online||blocked||!pulse||uint32_t(millis()-pulse)>3200||req=='L'||req=='Z'||quiet){
  stop(now);
  if(!online||blocked)disable();
  return;
 }
 if(!running){
  if(!ring||!batch||!inputPcm||now-stopped<120||M5.Speaker.isPlaying())return;
  M5.Speaker.end();
  if(!M5.Mic.begin()){speakerOn();stopped=now;return;}
  bearing=Bearing{};side=0;
  queued=done=0;
  running=true;
 }
 uint32_t finished=queued-M5.Mic.isRecording();
 while(done<finished){
  if(done>0){
   auto samples=inputPcm+(done%4)*BLOCK*2;
   side=bearing.measure(samples,BLOCK,now);
   push(samples);
  }
  ++done;
 }
 while(M5.Mic.isRecording()<2&&queued-done<3){
  if(!M5.Mic.record(inputPcm+(queued%4)*BLOCK*2,BLOCK*2,16000,true)){stop(now);return;}
  ++queued;
 }
}
int collect(){
 uint32_t end=produced.load(),start=consumed.load();
 if((!running&&!duplex)||!renewed){consumed=end;return 0;}
 if(end-start>10)start=end-10;
 int size=0;
 for(;start!=end;++start){
  memcpy(batch+size,ring+(start%N)*Bytes,Bytes);
  size+=Bytes;
 }
 consumed=end;
 return size;
}
}
