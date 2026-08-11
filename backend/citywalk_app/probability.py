def sharp_softmax(distances, temperature=0.2, threshold=0.05):
    inv_dist = 1 / (distances + 1e-6)
    inv_dist = inv_dist ** (1 / temperature)
    probs = inv_dist / inv_dist.sum(axis=1, keepdims=True)
    probs[probs < threshold] = 0
    probs = probs / probs.sum(axis=1, keepdims=True)
    return probs

def sharp_gmm_probs(probs, temperature=0.5, threshold=0.05):
    probs = probs ** (1 / temperature)
    probs = probs / probs.sum(axis=1, keepdims=True)
    probs[probs < threshold] = 0
    probs = probs / probs.sum(axis=1, keepdims=True)
    return probs
