#include "../firmware/RoboOS/Codec.h"
#include <cstdio>
int main(){
 IMA encoder,decoder;
 int16_t p[2];
 while(fread(p,2,2,stdin)==2){
  int a=encoder.encode(p[0]),b=encoder.encode(p[1]);
  putchar((a<<4)|b);
  p[0]=decoder.decode(a);p[1]=decoder.decode(b);
  fwrite(p,2,2,stdout);
 }
}
