#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void speak(const char *text) {
    char command[256];
    snprintf(command, sizeof(command), "espeak '%s'", text);
    system(command);
}

int main() {
    const char *text = "Hello, this is a more advanced text-to-speech program using eSpeak.";
    speak(text);
    return 0;
}