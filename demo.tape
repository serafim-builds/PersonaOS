# PersonaOS — VHS recording config.
#
# Build:  brew install vhs && cd personaos && vhs demo.tape
# Output: demo.gif (referenced from README.md)
#
# The actual scene lives in demo.sh — this file just runs it under VHS
# and captures the result. Tweak demo.sh for content; tweak this file
# for window size, theme, font.

Output demo.gif

Set FontSize 16
Set Width 1280
Set Height 720
Set Theme "Github"
Set Padding 24
Set Shell bash

Hide
Type "bash demo.sh"
Enter
Sleep 300ms
Show

Sleep 55s
