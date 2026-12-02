# Same engineering output budget as the previously displayed VGA project.
set_false_path -from [get_ports reset_high]
# Asynchronous UART is sampled by the explicit ASYNC_REG synchronizer.
set_false_path -from [get_ports uart_rx]
set pixel_clock [get_clocks -of_objects [get_pins u_clock/pixel_buffer/O]]
set_output_delay -clock $pixel_clock -max 5.000 [get_ports vga_*]
set_output_delay -clock $pixel_clock -min 0.000 [get_ports vga_*]
set_clock_uncertainty -hold 0.100 $pixel_clock
# UART TX is asynchronous to the host; bit timing is checked in the UART tests.
set_false_path -to [get_ports uart_tx]
