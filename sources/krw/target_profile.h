#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

// Exact-carrier behavior overrides for builds whose native zero carrier
// cannot redirect its zero store.  ZeroViaExact uses the exact-write graph to
// publish zeroes; HeapLogVector leaves the fake procedure's log vector empty
// so repeated exact loads allocate and grow a real heap vector instead of
// freeing the scratch log buffer.
enum {
    KRWExactCarrierFeatureZeroViaExact = 1u << 0,
    KRWExactCarrierFeatureHeapLogVector = 1u << 1,
};

typedef struct {
    const char *identifier;
    const char *machine;
    const char *build;
    // Exact-build runtime seal.  When set, kern.version must contain this
    // substring, and a readable kern.uuid must match requiredKernelUUID.
    const char *requiredKernelVersionSubstring;
    const char *requiredKernelUUID;
    // When set, the kernelcache handed to the slide resolver must hash to this
    // exact SHA-256 before any address is accepted.  The proprietary image is
    // provisioned out-of-band (app Documents/Caches or an explicit path), never
    // committed to the repository.
    const char *kernelcacheSHA256;
    // Runtime-sealed public API surface for this exact profile.
    uint64_t capabilities;
    // vPhone presents itself as a VM through _ANEDeviceInfo, which makes the
    // ANE framework reject valid precompiled carriers before the driver sees
    // them.  Only profiles that explicitly need that guest workaround set this;
    // physical hardware never patches the shared class method.
    uint32_t patchANEDeviceInfoIsVirtualMachine;

    // The disclosure validates its exact kernelcache against the running
    // build, then this profile independently seals the expected static base.
    uint64_t staticKernelBase;
    uint64_t imageSize;
    uint64_t traceRingBase;
    uint64_t traceRingCounter;
    uint64_t scratchBase;
    uint64_t scratchSize;
    uint64_t textExecBase;
    uint64_t textExecProbeSize;
    uint64_t hostVMInfo64ControlBase;
    uint64_t hostVMInfo64DataBase;
    size_t hostVMInfo64Size;
    // Optional exact-build kernel string buffer readable and writable through
    // sysctl kern.hostname. Nonzero selects the hostname result sink instead
    // of the HOST_VM_INFO64 cache relay (vPhone marks local tasks platform,
    // which bypasses the host_statistics64 rate-limit cache).
    uint64_t hostnameReadoutBase;
    // Exact-build host_statistics64 cache record used for bounded bulk
    // copyout. Zero disables the cache-pointer backend for that profile.
    uint64_t bulkReadControlBase;
    uint64_t bulkReadDataBase;
    uint32_t bulkReadFlavor;
    uint32_t bulkReadCount;
    // A second frozen cache observes bulkReadControlBase+0x18 as data. This
    // acknowledges each primary-pointer store before it can be dereferenced.
    uint64_t bulkReadAckControlBase;
    uint64_t bulkReadAckDataBase;
    uint32_t bulkReadAckFlavor;
    uint32_t bulkReadAckCount;
    // Optional base of the post-parser {auxiliary, read-envelope} pointer
    // pair.  Zero means the target's caller uses the legacy pair below.
    uint32_t readPostObjectLinkOffset;
    uint32_t readSinkLowPlane;
    uint32_t readSinkHighPlane;
    uint32_t hwxCPUSubtype;

    const char *readTemplate;
    size_t readTemplateSize;
    const char *readTemplateSHA256;
    const char *writeTemplate;
    size_t writeTemplateSize;
    const char *writeTemplateSHA256;
    uint32_t writeLowPlane;
    uint32_t writeHighPlane;
    uint32_t exactBindVectorOffset;
    // Zero selects the legacy exact-carrier descriptor vector at +0x2748,
    // which intentionally overlays the read link pair and is repaired before
    // each exact write.  A profile validated with a separate vector (vPhone)
    // pins its offset here so existing profile layouts stay unchanged.
    uint64_t exactDescriptorVectorOffset;
    // Zero selects the legacy H16/H18 caller-procedure plane derivation.
    // Nonzero pins the exact build's stack plane (231 for the 24A446 vPhone
    // H16 build).
    uint32_t exactCallerProcedureLowPlane;
    uint32_t exactCarrierFeatures;
    // Optional offset from scratchBase of a zeroed reset procedure used by
    // exact-zero carriers that must retarget procedure+0x118 downward (the
    // unsigned-max carrier cannot lower the field). Zero disables the reset
    // procedure and keeps the legacy bounded retarget path.
    uint64_t exactResetProcedureOffset;
    // Explicitly opt this profile out of the full unaligned 13-byte
    // cross-qword proof when the guest's carrier-load budget cannot complete
    // it reliably.  Such a profile must not advertise the corresponding
    // UnalignedBufferIO/CrossQwordIO/CrossPageIO/NeighborPreserving bits;
    // runProof fails closed if the capability mask and proof gate disagree.
    uint32_t proofAlignedOnly;
    const char *exactWriteTemplate;
    size_t exactWriteTemplateSize;
    const char *exactWriteTemplateSHA256;
    const char *zeroTemplate;
    size_t zeroTemplateSize;
    const char *zeroTemplateSHA256;
    uint32_t zeroMapCount;
} KRWTargetProfile;

FOUNDATION_EXPORT const KRWTargetProfile *_Nullable
KRWTargetProfileFind(NSString *machine, NSString *build);

FOUNDATION_EXPORT NSString *KRWTargetProfileName(const KRWTargetProfile *profile);

NS_ASSUME_NONNULL_END
