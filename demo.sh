#!/usr/bin/env bash
# PersonaOS — cinematic demo script.
#
# Drives a deterministic terminal session showing the agent saving a
# fact, surfacing a conflict, and committing each accepted change as
# its own entry in git history. Not a real Claude session — a scripted
# demo so the GIF is reproducible and timing always lands.
#
# Build:  vhs demo.tape   (records this script into demo.gif)
# Watch:  bash demo.sh    (preview straight in your terminal)

set -e

RESET=$'\033[0m'
DIM=$'\033[2m'
BOLD=$'\033[1m'
ORANGE=$'\033[38;5;208m'
GREEN=$'\033[38;5;71m'
YELLOW=$'\033[38;5;179m'
GRAY=$'\033[38;5;245m'
RED_DIM=$'\033[38;5;174m'
GREEN_DIM=$'\033[38;5;108m'

clear

say_user() {
    local text="$1"
    printf "%s❯%s " "$ORANGE" "$RESET"
    for ((i=0; i<${#text}; i++)); do
        printf '%s' "${text:i:1}"
        sleep 0.035
    done
    echo
}

say_agent() {
    printf "  %s\n" "$1"
}

say_agent_dim() {
    printf "  %s%s%s\n" "$GRAY" "$1" "$RESET"
}

ack() {
    printf "  %s✓%s %s\n" "$GREEN" "$RESET" "$1"
}

warn() {
    printf "  %s⚠%s %s\n" "$YELLOW" "$RESET" "$1"
}

diff_minus() {
    printf "  %s    %s%s\n" "$RED_DIM" "$1" "$RESET"
}
diff_plus() {
    printf "  %s    %s%s\n" "$GREEN_DIM" "$1" "$RESET"
}

shell_prompt() {
    local cmd="$1"
    printf "%s~/personaos%s %s\$%s " "$DIM" "$RESET" "$ORANGE" "$RESET"
    for ((i=0; i<${#cmd}; i++)); do
        printf '%s' "${cmd:i:1}"
        sleep 0.035
    done
    echo
}

git_line() {
    printf "%s%s%s  %s\n" "$DIM" "$1" "$RESET" "$2"
}

# -- Scene ------------------------------------------------------------

printf "%s\$ %sclaude\n" "$DIM" "$RESET"
sleep 1
say_agent_dim "Claude Code · PersonaOS auto-loaded"
echo
sleep 0.6

say_user "let's start onboarding"
sleep 0.8
say_agent "Hi. I'll ask a few short questions to set up your profile."
say_agent_dim "Your name?"
echo
sleep 0.7

say_user "Serafim"
sleep 0.6
ack "recorded ${BOLD}[[profile-me]]${RESET}"
say_agent_dim "Where do you work?"
echo
sleep 0.7

say_user "Anthropic"
sleep 0.6
ack "updated ${BOLD}profile-me${RESET}: employer"
echo
sleep 1.6

say_user "actually, I work at Google now"
sleep 1
warn "this contradicts what's recorded:"
diff_minus "employer: Anthropic"
diff_plus "employer: Google     (new)"
echo
say_agent_dim "Update, keep both, or are these different things?"
echo
sleep 1.2

say_user "update"
sleep 0.6
ack "updated ${BOLD}profile-me${RESET}: employer"
echo
sleep 1.6

shell_prompt "git -C .vault log --oneline"
sleep 0.5
git_line "b3c1f4a" "update profile-me: employer"
git_line "8a9d2e1" "update profile-me: employer"
git_line "3e7d910" "add profile-me"
echo
sleep 2
