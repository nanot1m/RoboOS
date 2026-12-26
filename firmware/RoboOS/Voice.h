#pragma once
#include <atomic>
#include "Codec.h"
// The main loop owns I2S. The TLS task only accesses completed buffers.
enum VoicePhase { Rest, Listening, Recorded, Waiting, PlayReady, Playing, Receiving, AudioFault, Sending };
std::atomic<int> voice{Rest},meter{0},voiceRequest{0},micPeak{0};
std::atomic<bool> quiet{false};
constexpr size_t BLOCK=1600,MAX_BLOCKS=120,PLAY_BYTES=768000;
int16_t *inputPcm=nullptr,*outputPcm=nullptr;
uint32_t audioSince=0,heldSince=0;
size_t blocks=0,queued=0,playBytes=0;
std::atomic<int> complete{0},sessionNo{0};
uint32_t playedCount=0;
int answerSign=0;
int loud=0,silent=0,noise=0;
bool held=false;
void initVoice(){
 inputPcm=(int16_t*)ps_malloc(BLOCK*MAX_BLOCKS*2);
 outputPcm=(int16_t*)ps_malloc(PLAY_BYTES);
}
void speakerOn(){
 M5.Mic.end();
 M5.Speaker.begin();M5.Speaker.setVolume(Levels::toneLevel());
}
#include "Wake.h"
#include "Duplex.h"
void resetVoice(){
 if(voice==Listening)speakerOn();
 if(voice==Playing){M5.Speaker.stop();M5.Speaker.end();M5.Speaker.begin();}
 M5.Speaker.setVolume(Levels::toneLevel());meter=0;voice=Rest;
}
void voiceTick(uint32_t now,bool top,bool online,bool blocked){
 int req=voiceRequest.exchange(0);
 if(!top){heldSince=0;held=false;}
 if(top&&!heldSince)heldSince=now;
 if(top&&!held&&now-heldSince>800){
  held=true;
  req=voice==Listening?'E':voice==Rest?'L':'Z';
 }
 Wake::tick(now,online,blocked,req);
 if(Duplex::started){
  if(blocked||!online||req=='Z'||quiet||now-audioSince>25500)Duplex::cancel=true;
  if(Duplex::busy)return;
  Duplex::started=false;speakerOn();
  voice=Duplex::failed&&!Duplex::cancel?PlayReady:Rest;
  return;
 }
 if(voice==Receiving||voice==Sending)return;
 if(blocked||!online||req=='Z'||(req=='q'&&voice==Playing)){
  if(voice!=Rest)resetVoice();
  return;
 }
 if(req=='L'&&(voice==Rest||voice==AudioFault)){
  audioSince=now;blocks=queued=0;noise=loud=silent=0;micPeak=0;meter=0;
  complete=0;sessionNo++;voice=Listening;
  M5.Speaker.stop();M5.Speaker.end();
  if(!inputPcm||!M5.Mic.begin()){speakerOn();voice=AudioFault;return;}
 }
 if(voice==Listening){
  size_t finished=queued-M5.Mic.isRecording();
  while(blocks<finished){
   int16_t *samples=inputPcm+blocks*BLOCK;
   double sum=0,sq=0;
   for(int i=0;i<BLOCK;i++){int v=samples[i];sum+=v;sq+=double(v)*v;}
   double avg=sum/BLOCK;
   int level=sqrt(fmax(0,sq/BLOCK-avg*avg));
   meter=level;if(level>micPeak)micPeak=level;
   if(blocks==1)noise=constrain(level,40,220);
   if(blocks>1){
    noise=min(noise,level);
    if(level>max(100,noise*3/2)){loud++;silent=0;}else silent++;
   }
   ++blocks;complete=blocks;
  }
  if(req=='E'||blocks>=MAX_BLOCKS||now-audioSince>13000){
   speakerOn();meter=0;audioSince=now;
   voice=blocks>=3?Recorded:AudioFault;
   return;
  }
  while(queued<MAX_BLOCKS&&M5.Mic.isRecording()<2){
   if(!M5.Mic.record(inputPcm+queued*BLOCK,BLOCK,16000)){
    speakerOn();voice=AudioFault;return;
   }
   ++queued;
  }
 }else if(voice==PlayReady){
  if(quiet){resetVoice();return;}
  if(Duplex::requested&&Wake::renewed&&inputPcm&&Wake::ring&&Wake::batch){
   Duplex::requested=false;M5.Speaker.end();
   Duplex::cancel=false;Duplex::busy=true;
   if(xTaskCreatePinnedToCore(Duplex::task,"duplex",12288,nullptr,5,nullptr,1)==pdPASS){
    Duplex::started=true;audioSince=now;playedCount++;voice=Playing;return;
   }
   Duplex::busy=false;speakerOn();
  }
  M5.Speaker.setVolume(Levels::speech());
  if(!M5.Speaker.playRaw(outputPcm,playBytes/2,16000,false,1,0,true)){voice=AudioFault;audioSince=now;return;}
  audioSince=now;playedCount++;voice=Playing;
 }else if(voice==Playing){
  if(now-audioSince>100&&!M5.Speaker.isPlaying()){M5.Speaker.setVolume(Levels::toneLevel());voice=Rest;}
  else if(now-audioSince>25500)resetVoice();
 }else if((voice==AudioFault&&now-audioSince>3500)||(voice==Waiting&&now-audioSince>55000))resetVoice();
}
bool audioPacket(WiFiClientSecure &net,char cmd){
 if(cmd=='L'||cmd=='E'||cmd=='Z'){voiceRequest=cmd;return true;}
 if(cmd=='B'||cmd=='D'){
  String size=net.readStringUntil('\n');
  int n=size.toInt();
  if(n<=0||n>PLAY_BYTES/4||!outputPcm){net.stop();return true;}
  int expected=Waiting;
  bool use=voice.compare_exchange_strong(expected,Receiving);
  if(!use){expected=Rest;use=voice.compare_exchange_strong(expected,Receiving);}
  if(!use){net.stop();return true;}
  int got=0;
  uint32_t progress=millis();
  while(got<n){
   if(millis()-progress>3300){voice=Rest;net.stop();return true;}
   int avail=net.available();
   if(avail<=0){delay(1);continue;}
   int k=net.read((uint8_t*)outputPcm+got,min(avail,n-got));
   if(k>0){got+=k;progress=millis();}else delay(1);
  }
  // Move packed bytes above the output to decode in place.
  uint8_t* src=(uint8_t*)outputPcm+PLAY_BYTES-n;
  memmove(src,outputPcm,n);
  IMA decoder;
  for(int i=0;i<n;++i){
   int pair=src[i];
   outputPcm[i*2]=decoder.decode(pair>>4);
   outputPcm[i*2+1]=decoder.decode(pair&15);
  }
  answerSign=size.endsWith("++")?2:size.endsWith("--")?-2:size.endsWith("+")?1:size.endsWith("-")?-1:0;
  Duplex::requested=cmd=='D';playBytes=n*4;voice=PlayReady;
  return true;
 }
 if(cmd=='F'&&(voice==Listening||voice==Recorded)){
  static int current=-1,offset=0;
  static IMA encoder;
  static uint8_t packed[BLOCK*5];
  if(current!=sessionNo){current=sessionNo;offset=0;encoder=IMA();}
  int ready=complete.load();
  int count=min(10,max(0,ready-offset));
  for(int i=0;i<count*int(BLOCK);i+=2){
   int first=encoder.encode(inputPcm[offset*BLOCK+i]);
   int second=encoder.encode(inputPcm[offset*BLOCK+i+1]);
   packed[i/2]=(first<<4)|second;
  }
  offset+=count;
  int expected=Recorded;
  bool done=offset==complete.load()&&voice.compare_exchange_strong(expected,Sending);
  int bytes=count*BLOCK/2;
  net.printf("A%d %d %d %d\n",bytes,done?1:0,meter.load(),current);
  if(bytes&&net.write(packed,bytes)!=size_t(bytes)){
   net.stop();voiceRequest='Z';if(done)voice=Rest;return true;
  }
  if(done){
   memset(inputPcm,0,ready*BLOCK*2);
   voice=Waiting;
  }
  return true;
 }
 return false;
}
