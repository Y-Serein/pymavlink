"""Wire compatibility of the default and opt-in MAVLink 2 headers."""
import binascii
import os
import struct
import subprocess
import sys
import unittest


class FramingTest(unittest.TestCase):
    def run_probe(self, private):
        env = os.environ.copy()
        env.pop('MAVLINK_PRIVATE16', None)
        env.pop('MAVLINK20', None)
        if private:
            env['MAVLINK_PRIVATE16'] = '1'
        else:
            env['MAVLINK20'] = '1'
        subprocess.check_call([sys.executable, __file__, '--probe'], env=env)

    def test_standard(self):
        self.run_probe(False)

    def test_private16(self):
        self.run_probe(True)


def check_frames():
    from pymavlink import mavutil
    dialect = mavutil.mavlink
    private = os.environ.get('MAVLINK_PRIVATE16') == '1'
    sysid = 257 if private else 1
    mav = dialect.MAVLink(None, srcSystem=sysid, srcComponent=17)
    msg = mav.heartbeat_encode(2, 3, 4, 5, 6)
    frame = msg.pack(mav)
    # Reference frames from the Private16 C encoder and the standard Python encoder.
    expected = ('fd09000000000101110000000500000002030406031b64' if private else
                'fd090000000111000000050000000203040603725a')
    assert frame == binascii.unhexlify(expected)
    if private:
        full = mav.logging_data_encode(0x1234, 3, 17, 249, 1, [42]*249).pack(mav)
        assert full[1:3] == b'\x00\x01'
        msgs = mav.parse_buffer(frame + full)
        assert [m.get_srcSystem() for m in msgs] == [257, 257]
        assert msgs[1].target_system == 0x1234
    else:
        mav.srcSystem = 257
        with unittest.TestCase().assertRaises(struct.error):
            msg.pack(mav)


if __name__ == '__main__':
    if sys.argv[1:] == ['--probe']:
        check_frames()
    else:
        unittest.main()
