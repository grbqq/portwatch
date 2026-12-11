"""collect.py ayrıştırıcı testleri — sisteme dokunmadan, örnek çıktılarla."""

import unittest

from portwatch.collect import Listener, parse_lsof, parse_netstat


LSOF_SAMPLE = """COMMAND     PID USER   FD   TYPE             DEVICE SIZE/OFF NODE NAME
node       4821 naim   23u  IPv6 0x1234567890      0t0  TCP *:3000 (LISTEN)
python3    5120 naim    5u  IPv4 0xabcdef1234      0t0  TCP 127.0.0.1:8000 (LISTEN)
sshd        122 root    3u  IPv4 0x9876543210      0t0  TCP *:22 (LISTEN)
"""

NETSTAT_MACOS = """Active Internet connections (including servers)
Proto Recv-Q Send-Q  Local Address          Foreign Address        (state)
tcp46      0      0  *.8080                 *.*                    LISTEN
tcp4       0      0  127.0.0.1.5432         *.*                    LISTEN
tcp4       0      0  127.0.0.1.5555         127.0.0.1.9999         ESTABLISHED
"""

NETSTAT_LINUX = """Active Internet connections (only servers)
Proto Recv-Q Send-Q Local Address           Foreign Address         State
tcp        0      0 0.0.0.0:8080            0.0.0.0:*               LISTEN
tcp6       0      0 [::]:443                [::]:*                  LISTEN
tcp        0      0 10.0.0.2:5555           10.0.0.9:4444           ESTABLISHED
"""


class LsofTests(unittest.TestCase):
    def test_parses_all_listeners(self):
        listeners = parse_lsof(LSOF_SAMPLE)
        self.assertEqual(len(listeners), 3)
        self.assertEqual({item.port for item in listeners}, {3000, 8000, 22})

    def test_keeps_process_and_pid(self):
        listeners = {item.port: item for item in parse_lsof(LSOF_SAMPLE)}
        self.assertEqual(listeners[3000].process, "node")
        self.assertEqual(listeners[3000].pid, 4821)
        self.assertEqual(listeners[8000].address, "127.0.0.1")

    def test_ignores_header_and_blank_lines(self):
        self.assertEqual(parse_lsof("COMMAND PID USER\n\n"), [])


class NetstatTests(unittest.TestCase):
    def test_macos_format(self):
        listeners = parse_netstat(NETSTAT_MACOS)
        self.assertEqual({item.port for item in listeners}, {8080, 5432})
        self.assertEqual(listeners[0].proto, "tcp")

    def test_linux_format(self):
        listeners = parse_netstat(NETSTAT_LINUX)
        self.assertEqual({item.port for item in listeners}, {8080, 443})

    def test_only_listen_state(self):
        ports = {item.port for item in parse_netstat(NETSTAT_LINUX)}
        self.assertNotIn(5555, ports)


class ListenerTests(unittest.TestCase):
    def test_key_ignores_process(self):
        first = Listener(port=80, address="*", process="nginx", pid=1)
        second = Listener(port=80, address="*", process="apache", pid=2)
        self.assertEqual(first.key(), second.key())

    def test_as_dict_roundtrip(self):
        listener = Listener(port=22, address="0.0.0.0", proto="tcp", process="sshd", pid=99)
        self.assertEqual(listener.as_dict()["port"], 22)
        self.assertEqual(listener.as_dict()["pid"], 99)


if __name__ == "__main__":
    unittest.main()
