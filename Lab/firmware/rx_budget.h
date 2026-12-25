/* RX-only. Defer routine refresh on a registered, quiet diagnostic receiver.
   Always process unsolicited bytes, errors, timeouts and failed registration.
   Does not switch modem power or change the availability of STOP or alarms. */
enum { RX_REFRESH_MS=100000u, RX_OPTIONAL_MS=4000u };
static inline bool optional_work(uint32_t phase_ms,bool priority){
 return priority || phase_ms%RX_REFRESH_MS<RX_OPTIONAL_MS;
}
#ifdef MGX_RADIO
static inline bool quiet_refresh(const Radio *r){
 return r->registered && r->probe==2 && !r->waiting && r->delay==10000u;
}
static inline const char *rx_poll(Radio *r,uint32_t now,bool priority){
 if(!priority && quiet_refresh(r) && now-r->waitAt<RX_REFRESH_MS)return NULL;
 return radio_poll(r,now);
}
static inline bool fresh_registration(const Radio *r,uint32_t now){
 return r->registered && quiet_refresh(r) && now-r->waitAt<10000u;
}
#endif
