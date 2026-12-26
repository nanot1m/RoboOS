from unittest.mock import patch,MagicMock
import setup_wifi as w

with patch.object(w,'device',return_value='/dev/mock'),patch.object(w,'address',return_value='192.168.1.2'),patch.object(w.serial,'Serial') as serial:
    dev=serial.return_value.__enter__.return_value
    dev.readline.side_effect=[b'camera log',b'Sight setup=1 multi=1 camera=1',b'camera log',b'SAVED']
    wizard=w.Wizard()
    with patch.object(w,'ask',side_effect=['Сеть'.encode(),b'test1234']):
        wizard.run()
    assert dev.write.call_args.args==(b'W'+ 'Сеть'.encode().hex().encode()+b' 7465737431323334 192.168.1.2\n',)
    assert wizard.saved and wizard.state(0)['usbReady']
    with patch.object(w.time,'monotonic',return_value=wizard.saved+65):
        assert 'Нет связи' in wizard.state(0)['wifiMessage']
        assert 'подключён' in wizard.state(wizard.saved+64)['wifiMessage']
    dev.reset_mock()
    with patch.object(w,'ask',side_effect=[b'network',b'short']):
        wizard.run()
    dev.write.assert_not_called()
    with patch.object(w,'device',return_value=None):
        wizard.run()
    assert 'USB' in wizard.message
    dev.write.assert_not_called()

    with patch.object(w,'ask',return_value=b'old'):
        dev.readline.side_effect=[b'Sight setup=1 multi=1 camera=1',b'SAVED']
        wizard.run(True)
        assert dev.write.call_args.args==(b'^6f6c64\n',)
    with patch.object(w,'ask',side_effect=[b'new',b'test1234']):
        dev.readline.side_effect=[b'Sight setup=1 multi=1 camera=1',b'FULL']
        wizard.run()
        assert '8' in wizard.message and wizard.saved is None
print('USB provisioning OK')
