# Welcome to Sysmon!



## What is it?
- Sysmon is a personal project of mine that displays telemetry of a computer on a display module using an STM32 microcontroller
- Script --(UART)--> STM32 --(SPI)--> Display

https://github.com/user-attachments/assets/bf1041bc-45d1-4f41-a52b-6d6d411f3afb



## HOW TO RUN
1) Download the 'sysmon.zip' file and extract
2) Wire the display to the MCU using the pin wiring outlined below
3) Plug the MCU into the computer
4) Drag the 'sysmon.bin' file into the 'NOD_F446RE' drive
5) Double click 'sysmon_run.bat'

## Parts (Links below)
- Windows computer with minimum Python 3 installed 
- STM32 NUCLEO-F446RE 
- HiLetgo ILI9341 2.8 SPI TFT LCD Display

## Wiring

<img width="387" height="346" alt="image" src="https://github.com/user-attachments/assets/95866916-22a3-4773-b9d7-de2b69610f6a" />
<img width="542" height="347" alt="image" src="https://github.com/user-attachments/assets/da8ccbad-d69f-43a6-9550-b1428bff9524" />

 
**Host -> MCU**
- USB to USB Mini Cable

**MCU -> Display:**
- CN7-5 (VDD) -> Vcc
- CN7-8 (GND) -> GND
- CN10-17 (PB6) -> CS
- CN10-21 (PA9) -> RESET
- CN10-23 (PA8) -> DC
- CN7-36 (PC1) -> SDI (MOSI)
- CN10-25 (PB10) -> SCK
- CN7-16 (3V3) -> LED

## How it works
1) A Python script on a host computer scrapes telemetry data off the host computer: CPU, GPU (NVIDIA only), RAM usage, uptime of the host, battery and Windows estimate of remaining battery life (if applicable), network usage, and the current time 
2) About every second the script sends this data to the MCU as a formatted line over UART through a USB cable. Example here <img width="605" height="16" alt="image" src="https://github.com/user-attachments/assets/476f0859-e3c1-4b6f-85b0-3412b9299d24" />
3) The MCU parses the line and sends the correct draw commands to the display over SPI
4) The display reads the commands and draws the text on screen

## Design Choices
- Register level drivers for GPIO, UART, and SPI instead of HAL (Hardware Abstraction Layer) libraries. This taught me how the different peripherals work and was one of the main reasons to complete the project. 
- The CPU is polling until the RXNE flag changes, meaning a new byte has arrived from the host computer. This was chosen because our loop is purely sequential and the board has no other priorities while waiting for a new byte, thus no interrupts needed. While polling can miss bytes if the CPU is currently busy, I chose to have the script send an update every second so as to leave enough time for the CPU to finish processing the previous line.

## What I wrote vs. What's generated
- I wrote all of the GPIO, UART, and SPI drivers
- The clock setup is CubeMX-generated HAL code
- I had Claude write the script and the main loop as I wanted to focus on the hardware/software connection at the register level first before moving to a more CS focused part of the project. I intend to rewrite the script and the main loop myself over this winter break, so I can call the entire project my own. 


## Versions
| Version | Changes | Date |
|---|---|---|
| 1.0 | First release | Oct 29 |
| 1.1 | Debugged 1.0 | Oct 29 |
| 1.2 | Mentor code review changes | Nov 18 |
| 1.3 | Formatting, more telemetry | Nov 27 |

## Links:
- MCU: https://www.digikey.com/en/products/detail/stmicroelectronics/NUCLEO-F446RE/5347712
- Display: https://www.amazon.com/HiLetgo-240X320-Resolution-Display-ILI9341/dp/B073R7BH1B
- Windows computer: if you need a link for this, idk how you're here
