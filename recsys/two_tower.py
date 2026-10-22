"""Two-tower retrieval model (user tower + item tower) with an in-batch softmax loss.

The user tower encodes a list of past item ids (no user-id embedding), so the webapp can encode
any user from their current history. The item-id embedding table is shared by both towers.
"""
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F


def default_config(n_items=91447, n_categories=1, dim=64, hidden=(128,), cat_dim=16, max_hist=50):
    return {"n_items": n_items, "pad_idx": n_items, "max_hist": max_hist, "dim": dim,
            "hidden": list(hidden), "cat_dim": cat_dim, "n_categories": n_categories}


def item_categories(items: pd.DataFrame, n_items: int):
    """category_l2 of every item_idx as an integer code (0 = no category). Returns (codes, n_categories)."""
    cats = items.set_index("item_idx")["category_l2"].reindex(range(n_items))
    codes, uniques = pd.factorize(cats)          # NaN -> -1
    return (codes + 1).astype(np.int64), len(uniques) + 1


def mlp(d_in, hidden, d_out):
    layers, d = [], d_in
    for h in hidden:
        layers += [nn.Linear(d, h), nn.ReLU()]
        d = h
    layers.append(nn.Linear(d, d_out))
    return nn.Sequential(*layers)


class UserTower(nn.Module):
    def __init__(self, cfg, item_emb=None):
        super().__init__()
        self.pad_idx = cfg["pad_idx"]
        self.item_emb = item_emb if item_emb is not None else nn.Embedding(
            cfg["n_items"] + 1, cfg["dim"], padding_idx=cfg["pad_idx"])
        self.mlp = mlp(cfg["dim"], cfg["hidden"], cfg["dim"])

    def forward(self, hist):                       # hist (B, max_hist) long -> (B, dim)
        mask = (hist != self.pad_idx).unsqueeze(-1).float()
        summed = (self.item_emb(hist) * mask).sum(1)
        mean = summed / mask.sum(1).clamp(min=1.0)
        return F.normalize(self.mlp(mean), dim=-1)


class ItemTower(nn.Module):
    def __init__(self, cfg, item_emb, item_cat):
        super().__init__()
        self.item_emb = item_emb
        self.cat_emb = nn.Embedding(cfg["n_categories"], cfg["cat_dim"])
        self.register_buffer("item_cat", torch.as_tensor(item_cat, dtype=torch.long))
        self.mlp = mlp(cfg["dim"] + cfg["cat_dim"], cfg["hidden"], cfg["dim"])

    def forward(self, item_idx):                   # (B,) long -> (B, dim)
        x = torch.cat([self.item_emb(item_idx), self.cat_emb(self.item_cat[item_idx])], dim=-1)
        return F.normalize(self.mlp(x), dim=-1)


class TwoTower(nn.Module):
    def __init__(self, cfg, item_cat):
        super().__init__()
        shared = nn.Embedding(cfg["n_items"] + 1, cfg["dim"], padding_idx=cfg["pad_idx"])
        self.user = UserTower(cfg, shared)
        self.item = ItemTower(cfg, shared, item_cat)

    @torch.no_grad()
    def all_item_vectors(self, batch_size=16384):
        """Item vectors for item_idx 0..n_items-1, float32 numpy (n_items, dim), row = item_idx."""
        n = self.item.item_cat.shape[0]
        dev = self.item.item_cat.device
        out = [self.item(torch.arange(s, min(s + batch_size, n), device=dev)) for s in range(0, n, batch_size)]
        return torch.cat(out).float().cpu().numpy()


def in_batch_softmax_loss(u, i, targets, tau):
    """u, i: (B, dim) L2-normalised; targets: (B,) item ids. Row k must pick column k.
    Columns holding the same item as row k's target (duplicates) are not used as negatives."""
    logits = u @ i.T / tau
    same = targets.unsqueeze(0) == targets.unsqueeze(1)
    same.fill_diagonal_(False)
    logits = logits.masked_fill(same, float("-inf"))
    labels = torch.arange(len(u), device=u.device)
    return F.cross_entropy(logits, labels)


# ---- inference helpers for the webapp (CPU, one user at a time) ----
import json


def load_user_tower(artifact_dir):
    """Rebuild the user tower from two_tower_config.json and user_tower.pt (CPU, eval mode)."""
    with open(f"{artifact_dir}/two_tower_config.json") as f:
        cfg = json.load(f)
    tower = UserTower(cfg)
    tower.load_state_dict(torch.load(f"{artifact_dir}/user_tower.pt", map_location="cpu"))
    tower.cfg = cfg
    return tower.eval()


@torch.no_grad()
def encode_user(tower, history_item_idx):
    """Last 50 liked items, oldest first, padded on the right with PAD -> float32 (dim,), L2-normalised."""
    max_hist, pad = tower.cfg["max_hist"], tower.cfg["pad_idx"]
    hist = list(history_item_idx)[-max_hist:]
    ids = torch.full((1, max_hist), pad, dtype=torch.long)
    if hist:
        ids[0, :len(hist)] = torch.tensor(hist, dtype=torch.long)
    return tower(ids)[0].numpy().astype("float32")
