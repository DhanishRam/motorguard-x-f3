"""F3 independent pin-contract checks. Test both generated geometry and fresh Altium outputs."""
from pathlib import Path
import json,sys,re,csv
base=Path(__file__).resolve().parents[1]
for board in ['S1','T3','RX']:
    folder=base/(sys.argv[1] if len(sys.argv)>1 else 'CAD')/f'MGX-{board}-F3'
    raw=json.loads((folder/'engineering/board.json').read_text())
    nets={k:p['net'] for k,p in raw['pads'].items()}
    rx=board=='RX'
    def require(ref,seq):
        for pin,net in enumerate(seq.split(),1):
            assert nets.get(f'{ref}.{pin}')==net,(board,ref,pin,net)
    require('U9','GND GND GND GND '+('UPS_SDA UPS_SCL' if rx else 'SDA SCL')+' GND V33')
    require('U10','NRST GND V33 WD_PULSE V33')
    assert nets['U1.14']==('STOP_N' if rx else 'SUPPLY_OK')
    if rx:
        for i,pin,signal in [(1,15,'START_N'),(2,14,'STOP_N'),(3,16,'MUTE_N')]:
            require('SW'+str(i),signal+' GND')
            assert nets[f'U1.{pin}']==nets[f'SW{i}.1']==signal
        assert nets['U1.12']==nets['U10.4']=='WD_PULSE'
        require('U11','NC HMI_IN GND UART_RX V33')
        require('U12','GND UART_TX GND HMI_OUT RAW5')
    else:
        require('U3','V33 GND UART_RX TX_EN TX_EN UART_TX NC GND ISO_GND NC NC RS_A RS_B NC ISO_GND ISO5')
        require('J2','RS_A RS_B ISO_GND ISO5')
        require('J28','PANEL_GOOD RM_EN UPS_OK TAMP_OK GND')
        require('U6','V33 NC GND AI_PRESS AI_REMOTE AI_UPS AI_TAMP V33 SDA SCL')
        for i in range(3 if board=='T3' else 1):
            require('R'+str(13+4*i),f'ADC_I{i+1} VMID')
        for i,s in enumerate(['TEMP','DEPTH','TANK','FLOW','PRESS']):
            require('J'+str(21+i),'IN_'+s+' GND')
        assert not any(n=='GND' and x>96 and y<59 for n,x,y in raw['vias'])
    assert all(p['Connected_groups']=='1' for p in csv.DictReader((folder/'net-audit.csv').open()))
    print(board,len(nets),'pads, contract PASS')


