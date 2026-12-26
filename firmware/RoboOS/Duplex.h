#pragma once
#include <driver/i2s_std.h>
#include <esp_aec.h>
// The playback task owns both halves of CoreS3's shared audio bus.
namespace Duplex {
std::atomic<bool> busy{false},cancel{false},failed{false};
bool requested=false,started=false;
void amp(uint8_t reg,uint16_t value){
 uint8_t bytes[]={uint8_t(value>>8),uint8_t(value)};
 M5.In_I2C.writeRegister(0x36,reg,bytes,2,400000);
}
void codecs(){
 // ES7210, two microphones, Philips stereo. AW88298, 16 kHz.
 const uint8_t adc[][2]={
 {0,255},{0,65},{1,31},{6,0},{7,32},{8,16},{9,48},{10,48},
 {32,10},{33,42},{34,10},{35,42},{2,193},{4,1},{5,0},{17,96},
 {64,66},{65,112},{66,112},{67,20},{68,20},{69,0},{70,0},
 {71,0},{72,0},{73,0},{74,0},{75,0},{76,255},{1,20}};
 for(auto &r:adc)M5.In_I2C.writeRegister8(0x40,r[0],r[1],400000);
 M5.In_I2C.bitOn(0x58,2,4,400000);
 amp(0x61,0x673);amp(4,0x4040);amp(5,8);amp(6,0x14c3);amp(12,100);
}
bool streamAudio(i2s_chan_handle_t tx,i2s_chan_handle_t rx,aec_handle_t *aec){
 const int n=aec_get_chunksize(aec);
 auto buf=(int16_t*)heap_caps_aligned_alloc(16,n*14,MALLOC_CAP_8BIT);
 if(!buf)return false;
 auto out=buf,in=buf+2*n,mic=buf+4*n,ref=buf+5*n,clean=buf+6*n;
 int used=0;
 bool ok=true;
 for(int pos=-3*n;pos<int(playBytes/2)+2*n&&!cancel;pos+=n){
  int gain=Levels::volume();
  for(int i=0;i<n;i++)
   out[i*2]=out[i*2+1]=ref[i]=(pos+i>=0&&pos+i<int(playBytes/2))?(int(outputPcm[pos+i])*gain*gain)/(24*60*60):0;
  size_t w=0,r=0;
  if(i2s_channel_write(tx,out,n*4,&w,160)!=ESP_OK||w!=n*4||
     i2s_channel_read(rx,in,n*4,&r,160)!=ESP_OK||r!=n*4){ok=false;break;}
  uint32_t pulse=Wake::renewed.load();
  if(!pulse||uint32_t(millis()-pulse)>3200||quiet){Wake::duplex=false;break;}
  for(int i=0;i<n;i++){mic[i]=in[i*2];ref[i]*=8;}
  aec_process(aec,mic,ref,clean);
  if(pos<0)continue;
  for(int i=0;i<n;i++){
   inputPcm[used++]=clean[i];
   if(used==BLOCK){Wake::push(inputPcm);used=0;}
  }
 }
 free(buf);
 return ok;
}
void task(void*){
 i2s_chan_handle_t tx=nullptr,rx=nullptr;
 auto aec=aec_create(16000,4,1,AEC_MODE_SR_LOW_COST);
 i2s_chan_config_t ch=I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1,I2S_ROLE_MASTER);
 ch.dma_frame_num=128;ch.dma_desc_num=8;ch.auto_clear=true;
 i2s_std_config_t c={};
 c.clk_cfg=I2S_STD_CLK_DEFAULT_CONFIG(16000);
 c.slot_cfg=I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT,I2S_SLOT_MODE_STEREO);
 c.gpio_cfg.mclk=GPIO_NUM_0;c.gpio_cfg.bclk=GPIO_NUM_34;c.gpio_cfg.ws=GPIO_NUM_33;
 c.gpio_cfg.dout=GPIO_NUM_13;c.gpio_cfg.din=GPIO_NUM_14;
 bool ok=false;
 if(aec&&i2s_new_channel(&ch,&tx,&rx)==ESP_OK&&
    i2s_channel_init_std_mode(tx,&c)==ESP_OK&&i2s_channel_init_std_mode(rx,&c)==ESP_OK){
  codecs();
  if(i2s_channel_enable(tx)==ESP_OK&&i2s_channel_enable(rx)==ESP_OK){
   Wake::duplex=true;
   ok=streamAudio(tx,rx,aec);
   Wake::duplex=false;
  }
  amp(4,0x4000);M5.In_I2C.bitOff(0x58,2,4,400000);
  M5.In_I2C.writeRegister8(0x40,0,255,400000);
 }
 for(auto channel:{tx,rx})if(channel){i2s_channel_disable(channel);i2s_del_channel(channel);}
 if(aec)aec_destroy(aec);
 failed=!ok;busy=false;
 vTaskDelete(nullptr);
}
}
