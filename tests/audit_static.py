#!/usr/bin/env python3

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
KRW = ROOT / "sources" / "krw"
RESOURCES = ROOT / "resources"

TEMPLATES = {
    "read_template.hwx": "40105d616b233d7cc629b5ab58f213d419ae00c2840d3d5771ce337b08cb1e24",
    "read_h12_template.hwx": "d877368e572f5f2fb95f4a4597ad199b2cae84e4f7d574418e3272fc045bd20b",
    "write_max_template.hwx": "e42142a4703dc6f575eda8ce3b3044a77a4b35b51b22a731455c3585d188e280",
    "write_exact6_template.hwx": "8c176a4379c7c7ad30558ba5452c3f1f573f7b3bb430ddff48ae14a08cc8b636",
    "zero_template.hwx": "2b75edc7f48c90260ede274c2934d835d4e3f9b918fd11e82a9aca9c5af44d63",
    "zero_h12_template.hwx": "f2bd0dbb4838a10763c8ba381cbedc551528b7c7dc40f285e0e1fd6e2fad16dc",
    "zero_h18_template.hwx": "c12e9328a4a7a0c16a402ad9a9706ba77c3a480853ebaab8f4db116c8747b83d",
    "zero_h18_s10_template.hwx": "e0c9b394a0b0153e317e539d0d823e4af85eb539035c92b5423e1718fca63e9c",
}


def read(path: Path) -> str:
    return path.read_text(errors="strict")


def main() -> None:
    for name, digest in TEMPLATES.items():
        assert hashlib.sha256((RESOURCES / name).read_bytes()).hexdigest() == digest
    profiles = read(KRW / "target_profile.m")
    for machine, build in (
        ("iPad16,1", "24B156"),
        ("iPhone12,1", "24B156"),
        ("iPhone12,3", "24B156"),
        ("iPhone12,8", "24B156"),
        ("iPhone12,8", "24A446"),
        ("iPhone18,4", "24A437"),
        ("iPhone19,2", "24A446"),
        ("iPhone99,11", "24A446"),
        ("iPhone19,4", "24A94425"),
        ("iPhone19,4", "24C65"),
    ):
        assert f'"{machine}"' in profiles
        assert f'"{build}"' in profiles

    for identifier, machine in (
        ("iphone99,11-24a446-vresearch1", "iPhone99,11"),
    ):
        start = profiles.index(f'"{identifier}"')
        vphone = profiles[start : profiles.index("\n};\n", start)]
        assert f'.machine = "{machine}",' in vphone
        assert ".hostnameReadoutBase = 0xfffffe0009a176e0ULL," in vphone
        assert ".writeLowPlane = 91," in vphone
        assert ".writeHighPlane = 92," in vphone
        assert ".exactCallerProcedureLowPlane = 231," in vphone
        assert ".exactDescriptorVectorOffset = 0x2780," in vphone
        assert ".patchANEDeviceInfoIsVirtualMachine = 1," in vphone
        assert ".proofAlignedOnly = 1," in vphone
        assert "KRWExactCarrierFeatureZeroViaExact |" in vphone
        assert "KRWExactCarrierFeatureHeapLogVector," in vphone
        vphone_caps = vphone[
            vphone.index(".capabilities =") : vphone.index(".staticKernelBase =")
        ]
        for removed in (
            "KRWCapabilityUnalignedBufferIO",
            "KRWCapabilityCrossQwordIO",
            "KRWCapabilityCrossPageIO",
            "KRWCapabilityNeighborPreserving",
        ):
            assert removed not in vphone_caps
        assert ".kernelcacheSHA256 =" in vphone
        assert "6800d19bad09f650d197dcadaad21048f2ee930ccf1bf38faef64d9a08282224" in vphone
        profile = json.loads(
            (ROOT / "device_profiles" / f"{identifier}.json").read_text()
        )
        assert profile["machine"] == machine
        assert profile["kernel_sha256"] == "6800d19bad09f650d197dcadaad21048f2ee930ccf1bf38faef64d9a08282224"
        assert "krw_probe_transcript" not in json.dumps(profile)
    # A single sealed candidate must still fail closed on a runtime seal
    # mismatch (for example an older iPhone99,11/24A446 cloudOS 26.4 guest).
    assert "matchCount <= 1" not in profiles
    assert "if (sealedCount > 0) return sealedMatch;" in profiles

    public = read(KRW / "krw.h")
    private = read(KRW / "krw_internal.h")
    app = read(SRC / "main.m")
    api = read(KRW / "krw_api.m")
    assert "@interface KRWContext" not in public
    assert "@interface KRWContext" in private
    assert 'setTitle:@"RUN TESTS"' in app
    assert "status = krw_run_probe();" in app
    assert "static int RunProofLocked(void)" in api
    proof_api = api[
        api.index("static int RunProofLocked(void)") : api.index("int krw_init(")
    ]
    assert "BOOL proofPassed = bulkProof ?" in proof_api
    assert "[gContext runBulkProbeWithError:&proofError]" in proof_api
    assert "[gContext runProofWithError:&proofError]" in proof_api
    assert "beginBulkReadSessionWithError" not in proof_api
    assert "endBulkReadSessionWithError" not in proof_api

    project = read(ROOT / "Terminus.xcodeproj" / "project.pbxproj")
    assert "PRODUCT_BUNDLE_IDENTIFIER = com.0xjohnny.Terminus;" in project
    assert "name = Terminus;" in project
    assert "/Users/" not in project
    assert "DEVELOPMENT_TEAM" not in project
    assert "preflight.m in Sources" not in project
    assert "kaslr_slide.c in Sources" in project
    assert "leak.c in Sources" in project
    assert "grabkernel.m in Sources" in project
    assert "kernelcache.iphone99,11-24a446-vresearch1.gz" not in project
    assert not (RESOURCES / "kernelcache.iphone99,11-24a446-vresearch1.gz").exists()
    assert not any("kernelcache" in path.name for path in RESOURCES.iterdir())

    engine = read(KRW / "krw.m")
    readme = read(ROOT / "readme.md")
    assert "- (BOOL)prefersBulkProof" in engine
    assert "return UsesH12NativeReadCarrier(_profile);" in engine
    assert "kDefaultExactDescriptorVectorOffset = 0x2748ULL" in engine
    assert "ExactDescriptorVectorOffset(_profile)" in engine
    assert "ExactDescriptorVectorOverlapsReadLinks(_profile)" in engine
    assert "KRW_KERNELCACHE_PATH" in engine
    assert "--kernelcache-path=" in engine
    assert "provisionedKernelcachePath" in engine
    assert "KASLR kernelcache SHA-256 mismatch" in engine
    assert "claimFreshScratchForCurrentBootWithError" in engine
    assert "fresh-scratch guard:" in engine
    assert "unaligned=1 cross_qword=1 neighbors=preserved restore=exact" in engine
    assert "proof_mode=unaligned-cross-qword" in engine
    assert "aligned=1 neighbors=preserved restore=exact proof_mode=aligned-profile-gate" in engine
    assert "aligned-only proof profile still advertises full unaligned buffer capabilities" in engine
    assert "patchANEDeviceInfoIsVirtualMachine" in engine
    assert '#import "kaslr_slide.h"' in engine
    assert "kslide_resolve(" in engine
    assert "https://x.com/ecc521" in readme
    assert "ecdsa521" not in readme
    assert "https://github.com/alfiecg24/libgrabkernel2" in readme
    assert "Alfie CG" in readme
    assert "for developing the ANE kernel exploit" in readme
    assert "research that helped exploit the" in readme
    assert "helped me exploit" not in readme
    assert readme.index("[Alfie CG]") > readme.index("### Additional credits")
    assert "out-of-band" in readme.lower()
    assert "kernelcache.iphone99,11-24a446-vresearch1" in readme
    assert "iphone17,3" not in profiles
    assert "Anvil99" not in readme
    transport = read(KRW / "transport.m")
    assert "patchANEDeviceInfoIsVirtualMachine" in transport
    assert "_framework && _patchANEDeviceInfoIsVirtualMachine" in transport
    print("PASS")


if __name__ == "__main__":
    main()
