#pragma once
#include <Preferences.h>
#include <atomic>
namespace Levels {
// Both percentages travel in one atomic word. Defaults preserve the previous output.
constexpr unsigned defaults=60*256+49;
std::atomic<unsigned> pair{defaults};
Preferences store;
unsigned saved=defaults,applied=defaults;
uint32_t changed=0;
int backlight=-1;
int volume(){return pair.load()>>8;}
int brightness(){return pair.load()&255;}
int speech(){return (volume()*108+30)/60;}
int toneLevel(){return (volume()*35+30)/60;}
int light(){return (brightness()*255+50)/100;}
void init(){
 store.begin("robo-levels",false);
 unsigned value=store.getUInt("pair",defaults);
 if((value>>8)<=100&&(value&255)<=100)saved=value;
 pair=saved;applied=saved;
}
void tick(uint32_t now,bool sleeping,bool dark,bool speaking){
 unsigned value=pair.load();
 if(value!=applied){
  if((value>>8)!=(applied>>8))M5.Speaker.setVolume(speaking?speech():toneLevel());
  applied=value;changed=now;
 }
 int target=dark?0:sleeping?min(light(),48):light();
 if(backlight!=target){M5.Display.setBrightness(target);backlight=target;}
 // Coalesce slider motion before writing flash.
 if(saved!=applied&&now-changed>=1200){
  if(store.putUInt("pair",applied)==sizeof(unsigned))saved=applied;
  changed=now;
 }
}
void command(WiFiClientSecure &net){
 String line=net.readStringUntil('\n');
 int a,b;char extra;
 if(sscanf(line.c_str(),"%d %d%c",&a,&b,&extra)==2&&a>=0&&a<=100&&b>=0&&b<=100)
  pair=unsigned(a*256+b);
 net.printf("V%d %d\n",volume(),brightness());
}
}
