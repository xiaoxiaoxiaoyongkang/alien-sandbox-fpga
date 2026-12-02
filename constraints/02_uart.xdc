# UART mapping: Minisys hardware manual v1.1, section 1.4.8, page 16;
# corroborated by the saved SUSTech Minisys_Uart.xdc.
# User confirmed the 2017-layout Type-C at the documented location, 2026-11-23.
# The physical COM enumeration/UART operation is still untested for this game.
set_property -dict {PACKAGE_PIN Y19 IOSTANDARD LVCMOS33} [get_ports uart_rx]
set_property -dict {PACKAGE_PIN V18 IOSTANDARD LVCMOS33} [get_ports uart_tx]
