#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

@interface KRWModelLoadResult : NSObject
@property(nonatomic) BOOL loaded;
@property(nonatomic) BOOL exceptionRaised;
@property(nonatomic) uint64_t programHandle;
@property(nonatomic) uint32_t numInputs;
@property(nonatomic) uint32_t numOutputs;
@property(nonatomic) uint64_t loadDurationNS;
@property(nonatomic, copy) NSString *tag;
@property(nonatomic, copy) NSString *modelFilename;
@property(nonatomic, copy) NSString *errorChain;
@property(nonatomic, strong, nullable) NSError *loadError;
@end

@interface KRWTransport : NSObject

@property(nonatomic, readonly) unsigned int qos;
// Explicit opt-in from the selected target profile.  Only the vPhone guest
// profile needs to mask _ANEDeviceInfo.isVirtualMachine so precompiled
// carriers reach the driver; physical profiles leave the shared class alone.
@property(nonatomic) BOOL patchANEDeviceInfoIsVirtualMachine;

- (BOOL)startWithError:(NSError **)error;
- (nullable KRWModelLoadResult *)loadModelData:(NSData *)data
                                           tag:(NSString *)tag
                                         error:(NSError **)error;
- (BOOL)acknowledgeObservedLoadResult:(KRWModelLoadResult *)result
                                error:(NSError **)error;
- (void)beginBufferedJournal;
- (void)endBufferedJournal;
- (void)beginBatchedJournal;
- (void)checkpointBatchedJournal;
- (void)endBatchedJournal;
- (void)setStopReadRetriesAfterObservedStore:(BOOL)enabled;
- (BOOL)drainPendingUnloadsWithTimeout:(NSTimeInterval)timeout
                                 error:(NSError **)error;

@end

NS_ASSUME_NONNULL_END
