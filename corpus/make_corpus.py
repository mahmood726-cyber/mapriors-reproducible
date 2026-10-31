"""Deterministic PREREG section 2 corpus; run from any working directory."""
import hashlib
import json
import math
from pathlib import Path
from statistics import NormalDist


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def sha256(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def grid(family, k, level, s):
    z = [NormalDist().inv_cdf((i - 0.5) / k) for i in range(1, k + 1)]
    if family == "binary":
        # Python round, like R round, uses IEC 60559 ties-to-even, not floor(x+0.5).
        r = [round(100 / (1 + math.exp(-(math.log(level / (1-level)) + s*t)))) for t in z]
        return {"r": r, "n": [100] * k}
    return {"y": [level + s*t for t in z], "se": [1 / math.sqrt(50)] * k, "n": [50] * k}


def build():
    configs = []
    def add(id, family, source, data=None, sigma=None, tau=None, beta_sd=None, **extra):
        binary = family == "binary"
        configs.append(dict(id=id, family=family, source=source, data=data, sigma=sigma,
            priors={"tau": {"distribution": "HalfNormal", "scale": tau if tau is not None else (1 if binary else sigma/2)},
                    "beta": {"distribution": "normal", "mean": 0, "sd": beta_sd if beta_sd is not None else (2 if binary else 10*sigma)}},
            robust_weights=[0.1, 0.2, 0.5],
            robustify_mean_rule={"rule": "fixed", "value": 0.5} if binary else {"rule": "MAP_mean"},
            postmix_new_data_rule={"rule": "round_0.3_n", "r": 12, "n": 40} if binary else {"rule": "MAP_mean_plus_0.5_sigma", "n": 40},
            index=len(configs)+1, seed=36000+len(configs)+1, **extra))
    for name in ["AS", "colitis", "transplant", "crohn"]:
        binary = name != "crohn"
        add(name, "binary" if binary else "continuous", "2a", sigma=None if binary else 88,
            beta_sd=2 if binary else 88, dataset=name)
    for k in [1, 2, 3, 5, 10]:
        for p in [0.05, 0.20, 0.50]:
            for s in [0, 0.3, 1.5]:
                add(f"bin_k{k}_p{p:.2f}_s{s:.1f}", "binary", "2b", grid("binary", k, p, s),
                    generator={"k": k, "p0": p, "s": s})
    for k in [1, 2, 3, 5, 10]:
        for m in [0, 5]:
            for s in [0, 0.2, 1.0]:
                add(f"cont_k{k}_m{m}_s{s:.1f}", "continuous", "2b", grid("continuous", k, m, s), sigma=1,
                    generator={"k": k, "m0": m, "s": s})
    add("P1", "binary", "2c", {"r": [0]*3, "n": [50]*3})
    add("P2", "binary", "2c", {"r": [50]*3, "n": [50]*3})
    add("P3", "binary", "2c", {"r": [1, 12, 15], "n": [5, 60, 70]})
    # PREREG leaves P4 p0 and P6 m0 unspecified: explicit grid defaults, not amendments.
    add("P4", "binary", "2c", grid("binary", 10, 0.20, 1.5), tau=0.5,
        generator={"k": 10, "p0": 0.20, "s": 1.5}, resolution="Unspecified p0 uses grid level 0.20; extreme s=1.5 as in 2b.")
    add("P5", "continuous", "2c", {"y": [2], "se": [3]}, sigma=1,
        resolution="Unspecified sigma and priors inherit continuous grid sigma=1, HN(0.5), N(0,10).")
    add("P6", "continuous", "2c", grid("continuous", 10, 0, 3), sigma=1,
        generator={"k": 10, "m0": 0, "s": 3}, resolution="Unspecified m0=0, sigma=1, n=50 and priors inherit grid.")
    assert len(configs) == len({c["id"] for c in configs}) == 85
    for c in configs:
        c["sha256"] = sha256(c)
    return {"schema_version": 1, "count": 85,
            "canonicalization": "UTF-8 Python json.dumps(sort_keys=True,separators=(comma,colon),ensure_ascii=True,allow_nan=False); configuration hash excludes its sha256; list hash includes configuration hashes; indices are 1-based",
            "sha256": sha256(configs), "configurations": configs}


if __name__ == "__main__":
    manifest = build()
    target = Path(__file__).with_name("manifest.json")
    target.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"configurations={manifest['count']} sha256={manifest['sha256']}")
