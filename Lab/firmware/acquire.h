/* Burst capture at 3200 scans per second using TIM3. Reset clock 16 MHz.
   Reject incomplete bursts. ADC reads are sequential in ascending channel order. */
#ifdef T3
static const uint8_t order[]={0,3,2,5,1,4};
#define ANALOG_MASK 0x333u
#else
static const uint8_t order[]={0,3};
#define ANALOG_MASK 3u
#endif
static volatile unsigned captured,dropped,completeAt;
static volatile int counts_q8[6],rotation;
static bool adcwait(uint32_t mask){
 for(unsigned i=0;i<2400;i++)if((ADC1->ISR&mask)==mask)return true;
 return false;
}
static bool analog_init(void){
 RCC->APBENR2|=RCC_APBENR2_ADCEN;
 RCC->APBENR1|=RCC_APBENR1_TIM3EN;
 (void)RCC->APBENR1;
 ADC1->CFGR2=ADC_CFGR2_CKMODE_0;
 ADC1->CR=ADC_CR_ADVREGEN;
 for(volatile unsigned i=0;i<500;i++)__NOP();
 ADC1->CR|=ADC_CR_ADCAL;
 if(!adcwait(ADC_ISR_EOCAL))return false;
 ADC1->ISR=ADC_ISR_EOCAL|ADC_ISR_CCRDY|ADC_ISR_ADRDY;
 ADC1->SMPR=5;
 ADC1->CHSELR=ANALOG_MASK;
 if(!adcwait(ADC_ISR_CCRDY))return false;
 ADC1->CR|=ADC_CR_ADEN;
 if(!adcwait(ADC_ISR_ADRDY))return false;
 TIM3->PSC=0;TIM3->ARR=4999;
 TIM3->EGR=TIM_EGR_UG;TIM3->SR=0;
 TIM3->DIER=TIM_DIER_UIE;
 NVIC_SetPriority(TIM3_IRQn,1);
 NVIC_EnableIRQ(TIM3_IRQn);
 TIM3->CR1=TIM_CR1_CEN;
 return true;
}
static void capture(void){
 TIM3->SR=0;
 if(captured>=64||ADC1->CR&ADC_CR_ADSTART)goto lost;
 ADC1->ISR=ADC_ISR_EOS|ADC_ISR_OVR;
 ADC1->CR|=ADC_CR_ADSTART;
 for(unsigned j=0;j<sizeof(order);j++){
  unsigned i=0;
  while(!(ADC1->ISR&ADC_ISR_EOC))if(++i>100)goto lost;
  frames[order[j]][captured]=(uint16_t)ADC1->DR;
 }
 if(!(ADC1->ISR&ADC_ISR_EOS)||(ADC1->ISR&ADC_ISR_OVR)||TIM3->SR&TIM_SR_UIF)goto lost;
 if(captured==63){TIM3->CR1=0;completeAt=ms;__DMB();}
 captured++;
 return;
lost:
 TIM3->CR1=0;captured=0;dropped++;
}
static void summarize(void){
 if(captured!=64)return;
 __DMB();
 for(unsigned i=0;i<sizeof(order);i++)counts_q8[order[i]]=frame_rms_q8(order[i]);
#ifdef T3
 rotation=phase_order();
#else
 rotation=0;
#endif
 captured=0;TIM3->CNT=0;TIM3->SR=0;TIM3->CR1=TIM_CR1_CEN;
}
