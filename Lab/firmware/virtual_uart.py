"""Couple three Cortex-M0+ images via their emulated UART registers."""
import argparse
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from emulate import run

ROOT = Path(__file__).resolve().parents[1]
if not __debug__:
    raise RuntimeError("Assertions required")


def boot(board, directory):
    elf = directory / (board + '.elf')
    subprocess.run([
        sys.executable, '-m', 'ziglang', 'cc', '-std=gnu11',
        '-target', 'thumb-freestanding-eabi', '-mcpu=cortex_m0plus', '-Os',
        '-Wall', '-Wextra', '-Werror', '-nostdlib', '-ffreestanding',
        '-fno-builtin', '-ffunction-sections', '-D' + board, '-DMGX_VIRTUAL_UART',
        '-Wl,--entry=Reset_Handler', '-Wl,--gc-sections',
        '-Wl,-T,firmware/device.ld', '-s', 'firmware/device.c', '-o', str(elf)
    ], cwd=ROOT, check=True)
    return run(board, False, elf)


def collect(panel, power):
    data = bytearray()
    for _ in range(32):
        data.extend(panel(ticks=10, supply=power)[0])
        if len(data) == 64:
            return bytes(data)
    raise RuntimeError('missing panel datagram')


def crc(data):
    result = 65535
    for b in data:
        result ^= b
        for _ in range(8):
            result = (result >> 1) ^ (0xa001 if result & 1 else 0)
    return result


def cycle(boards, sequence, inject=False, inputs=None):
    rx = boards['RX']
    result = {}
    for index, k in enumerate(('S1', 'T3'), 1):
        panel = boards[k]
        power = inputs[k] if inputs else sequence % 12 not in (index+2, index+3)
        packet = collect(panel, power)
        assert packet[:5] == b'MG\x01\x40' + bytes([index]) and not crc(packet)
        assert not packet[6] & 3 and packet[5] & 8 and not packet[7]
        assert not any(packet[24:29]) and packet[50:62] == b'\xff'*12
        seq, stamp, trip = struct.unpack_from('<III', packet, 12)
        assert seq == sequence and trip & 4096 and bool(packet[5] & 1) == power
        if inject:
            bad = bytearray(packet)
            bad[20] ^= 1
            assert not rx(bad)[0]
            assert not rx(packet[:21])[0] and not rx(ticks=55)[0] and not rx(packet[21:])[0]
            assert not rx(b'noise' + packet[:18] + packet[19:])[0]
        assert not rx(ticks=125)[0] and not rx(packet[:17])[0]
        ack, screen = rx(packet[17:])
        assert len(ack) == 64 and not crc(ack) and ack[7] == 1 and ack[29] == 76, (k,sequence,ack,screen)
        assert ack[:7]+ack[8:29]+ack[30:62] == packet[:7]+packet[8:29]+packet[30:62]
        assert k.encode()+b' HOLD' in screen and b'RUNNING' not in screen
        if inject:
            assert not rx(packet)[0]
            panel(ack[:-1] + bytes([ack[-1] ^ 1]), supply=power)
            assert panel.last_ack() != seq
        panel(ack, supply=power)
        assert panel.last_ack() == seq
        result[k] = dict(seq=seq, sampleMs=stamp, trip=trip, power=power,
                         battery=ack[29], receipt=panel.last_ack(),
                         display=screen.split(b'"')[1].decode())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stream', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        boards = {k: boot(k, Path(tmp)) for k in ('S1','T3','RX')}
    seq = 0
    while args.stream or seq < 12:
        inputs = None
        if args.stream:
            line = sys.stdin.readline(128)
            if not line:
                return
            inputs = json.loads(line)
            if set(inputs) != {'S1', 'T3'} or not all(type(v) is bool for v in inputs.values()):
                raise ValueError('Only simulated supply bits are accepted')
        seq += 1
        pair = cycle(boards, seq, not args.stream and seq == 1, inputs)
        if args.stream:
            print(json.dumps(pair), flush=True)
    _, screen = boards['RX'](ticks=1500)
    for k in ('S1','T3'):
        assert (k+' OFFLINE - UNKNOWN').encode() in screen
    print('PASS 3 ARM images, 24 panel frames and matched RX receipts, supply loss and return')
    print('PASS UART split frames, corruption, gap timeout, byte loss, replay, invalid ACK and HMI expiry')


if __name__ == '__main__':
    main()
