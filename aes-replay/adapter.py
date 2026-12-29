"""Portable implementation of the cached last-block 8B adapter in Sections 2.4–3.2.

Optional PyTorch dependency. Model features, output rows, training examples and
teacher scores are NOT bundled. Running this file tests synthetic tensors only.
See METHODS.md for the input contract. The replay scripts do not import PyTorch.
"""
from collections import defaultdict
import math
import torch
import torch.nn.functional as F

ARMS = ("CE", "KD", "shuffle", "mean", "pairCE", "pairKD", "pairShuffle",
        "pairMean", "hardCE", "hardKD", "hardShuffle", "hardMean", "hardPairCE",
        "hardPairKD", "hardPairShuffle", "hardPairMean", "origCE", "origKD")


def training_targets(scores, labels, status, added, hard, permutation):
    """Build the class means, shuffle contrast, repeated pairs and case weights."""
    size = len(labels)
    assert scores.shape == (size, 2, 5)
    assert not (hard & ~added).any()
    assert (labels >= 0).all() and (labels < 5).all() and (labels[status] < 3).all()
    assert sorted(permutation.cpu().tolist()) == list(range(size))
    assert (permutation != torch.arange(size, device=labels.device)).all()
    for v in (labels, status, added):
        assert (v[permutation] == v).all()
    logits = scores.detach().float().clone()
    logits[status, :, 3:] = -1e4
    teacher = torch.softmax(logits / 2, dim=-1)
    means = torch.empty_like(teacher)
    weights = 1 + hard.float()
    repeat = torch.empty_like(labels)
    strata = defaultdict(list)
    for i, key in enumerate(zip(added.tolist(), status.tolist(), labels.tolist())):
        strata[key].append(i)
    for (_, task, label), ids in strata.items():
        original = strata[False, task, label]
        assert len(ids) == len(original)
        repeat[ids] = labels.new_tensor(original)
        means[ids] = teacher[ids].mean(dim=0)
        weights[ids] /= weights[ids].mean()
    return {"kd": teacher, "mean": means, "shuffle": teacher[permutation]}, weights, repeat


def logits(x, residual, a, b, norm, output, status):
    h = residual + 2 * F.linear(F.linear(x, a), b)
    h = h.float()
    h = h * torch.rsqrt(h.square().mean(-1, keepdim=True) + 1e-6) * norm
    z = F.linear(h, output)
    z[status, :, 3:] = -1e4
    return z


def objective(z, labels, teacher, weights, arm):
    if arm not in ARMS:
        raise ValueError(arm)
    name = arm.lower()
    paired = "pair" in name
    lam = 0.0 if name.endswith("ce") else 0.35
    if paired:
        teacher = teacher.mean(1, keepdim=True).expand(-1, 2, -1)
    y = labels[:, None].expand(-1, 2)
    ce = F.cross_entropy(z.transpose(1, 2), y, reduction="none").mean(-1)
    kl = F.kl_div((z / 2).log_softmax(-1), teacher, reduction="none").sum(-1).mean(-1)
    per_pair = (1 - lam) * ce + 4 * lam * kl
    if paired:
        p = z.softmax(-1)
        per_pair = per_pair + 0.25 * (p[:, 0] - p[:, 1]).square().sum(-1)
    if name.startswith("hard"):
        per_pair = per_pair * weights
    return per_pair.mean()


def fit(x, residual, norm, output, labels, status, added, hard, scores,
        permutation, arm, seed):
    """Fit a rank-16 update to cached forward passes. Returns detached A and B."""
    assert x.shape == (192, 2, 12288) and residual.shape == (192, 2, 4096)
    assert norm.shape == (4096,) and output.shape == (5, 4096)
    assert all(not t.requires_grad for t in (x, residual, norm, output))
    soft, weights, repeat = training_targets(scores, labels, status, added, hard, permutation)
    teacher = soft[next((s for s in ("shuffle", "mean") if s in arm.lower()), "kd")]
    with torch.random.fork_rng(devices=[] if x.device.type == "cpu" else [x.device]):
        torch.manual_seed(seed)
        a = torch.nn.Parameter(x.new_empty((16, 12288)))
        torch.nn.init.kaiming_uniform_(a, a=math.sqrt(5))
        b = torch.nn.Parameter(x.new_zeros((4096, 16)))
        opt = torch.optim.AdamW([a, b], lr=0.0005, weight_decay=0.01)
        for _ in range(10):
            for batch in torch.randperm(192, device="cpu").split(8):
                ix = batch.to(x.device)
                if arm.startswith("orig"):
                    ix = repeat[ix]
                z = logits(x[ix], residual[ix], a, b, norm, output, status[ix])
                loss = objective(z, labels[ix], teacher[ix], weights[ix], arm)
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_([a, b], 1., error_if_nonfinite=True)
                opt.step()
    return a.detach(), b.detach()


def self_test():
    torch.manual_seed(8)
    torch.set_num_threads(1)
    y = torch.tensor([0, 0, 1, 1] * 2)
    status = torch.tensor([False, False, True, True] * 2)
    added = torch.arange(8) >= 4
    hard = added & (torch.arange(8) % 2 == 0)
    perm = torch.arange(8).reshape(4, 2).flip(1).reshape(-1)
    scores = torch.randn(8, 2, 5)
    t, w, repeat = training_targets(scores, y, status, added, hard, perm)
    assert repeat.tolist() == list(range(4)) * 2
    assert torch.allclose(w.reshape(4, 2).mean(1), torch.ones(4))
    assert torch.equal(t["shuffle"], t["kd"][perm]) and not t["kd"][status, :, 3:].any()
    x, h = torch.randn(8, 2, 7), torch.randn(8, 2, 4)
    a, b = torch.randn(2, 7, requires_grad=True), torch.randn(4, 2, requires_grad=True)
    z = logits(x, h, a, b, torch.ones(4), torch.randn(5, 4), status)
    for arm in ARMS:
        teacher = t[next((v for v in ("shuffle", "mean") if v in arm.lower()), "kd")]
        loss = objective(z, y, teacher, w, arm)
        da, db = torch.autograd.grad(loss, (a, b), retain_graph=True)
        assert all(torch.isfinite(v).all() and v.abs().sum() > 0 for v in (loss, da, db))
    ce = F.cross_entropy(z.reshape(-1, 5), y.repeat_interleave(2))
    assert torch.allclose(ce, objective(z, y, t["kd"], w, "CE"))
    print("Synthetic objective and gradient checks passed for all 18 conditions.")


if __name__ == "__main__":
    self_test()
