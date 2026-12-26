#import "demo_target.h"

#import <string.h>
#import <sys/sysctl.h>

static NSString *SystemValue(const char *name)
{
    size_t size = 0;
    if (sysctlbyname(name, NULL, &size, NULL, 0) != 0 || size < 2) {
        return @"";
    }

    NSMutableData *data = [NSMutableData dataWithLength:size];
    if (sysctlbyname(name, data.mutableBytes, &size, NULL, 0) != 0) {
        return @"";
    }
    return [NSString stringWithUTF8String:data.bytes] ?: @"";
}

RCDemoTarget RCDemoCurrentTarget(NSString **machineOut, NSString **buildOut)
{
    NSString *machine = SystemValue("hw.machine");
    NSString *build = SystemValue("kern.osversion");
    if (machineOut) *machineOut = machine;
    if (buildOut) *buildOut = build;

    if ([machine isEqualToString:@"iPhone12,8"] &&
        [build isEqualToString:@"24B156"]) {
        return RCDemoTargetLegacy24B156;
    }
    if ([machine isEqualToString:@"iPhone19,4"] &&
        [build isEqualToString:@"24A94425"]) {
        return RCDemoTargetDuo24A94425;
    }
    if ([machine isEqualToString:@"iPhone19,2"] &&
        [build isEqualToString:@"24A446"]) {
        return RCDemoTargetX1Phone24A446;
    }
    if ([machine isEqualToString:@"iPhone18,4"] &&
        [build isEqualToString:@"24A446"]) {
        char version[256] = {0};
        size_t size = sizeof(version);
        if (sysctlbyname("kern.version", version, &size, NULL, 0) == 0 &&
            strstr(version, "RELEASE_ARM64_VRESEARCH1")) {
            return RCDemoTargetX1Phone24A446;
        }
    }
    return RCDemoTargetUnsupported;
}
