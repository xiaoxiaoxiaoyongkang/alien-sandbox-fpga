# E-Elements Minisys hardware manual v1.1 p15, 1.4.6 / figure 1-10;
# user board introduction p9, 1.4.6 / figure 1-11: buzzer A19, +3.3V.
# This is documentary pin/electrical evidence, not a physical voltage/sound test.
set_property -dict {PACKAGE_PIN A19 IOSTANDARD LVCMOS33 DRIVE 4 SLEW SLOW} [get_ports buzzer]
# Audio is a generated waveform, not a bus sampled by an external clock.
set_false_path -to [get_ports buzzer]
