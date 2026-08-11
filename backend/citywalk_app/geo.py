import math


def haversine(lon1, lat1, lon2, lat2):
    """返回两点间直线距离（米）"""
    R = 6371000
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = math.sin(dlat/2)**2 + math.cos(lat1_rad)*math.cos(lat2_rad)*math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def tsp_optimize(points):
    """使用动态规划找到最短开放路径（哈密顿路径）"""
    n = len(points)
    if n == 0:
        return []
    
    # 计算所有点对之间的距离
    dist = [[0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1, n):
            d = haversine(points[i][0], points[i][1], points[j][0], points[j][1])
            dist[i][j] = d
            dist[j][i] = d
    
    # 动态规划表：dp[mask][i]表示访问过mask中的点，最后停在i的最短路径长度
    # 这里mask使用位掩码表示访问过的点
    dp = [[float('inf')]*n for _ in range(1<<n)]
    parent = [[-1]*n for _ in range(1<<n)]
    
    # 初始化：从每个点开始
    for i in range(n):
        dp[1<<i][i] = 0
    
    # 动态规划
    for mask in range(1<<n):
        for i in range(n):
            if dp[mask][i] == float('inf'):
                continue
            for j in range(n):
                if not (mask & (1<<j)):  # j没有被访问过
                    new_mask = mask | (1<<j)
                    if dp[new_mask][j] > dp[mask][i] + dist[i][j]:
                        dp[new_mask][j] = dp[mask][i] + dist[i][j]
                        parent[new_mask][j] = i
    
    # 找到最短开放路径（访问所有点）
    full_mask = (1<<n) - 1
    min_dist = float('inf')
    last_point = -1
    for i in range(n):
        if dp[full_mask][i] < min_dist:
            min_dist = dp[full_mask][i]
            last_point = i
    
    # 重建路径
    path = []
    mask = full_mask
    curr = last_point
    while curr != -1:
        path.append(curr)
        next_curr = parent[mask][curr]
        mask &= ~(1<<curr)
        curr = next_curr
    
    return path[::-1]  # 反转得到从起点开始的路径

def calculate_route_linear_distance(pois):
    """计算按给定顺序 pois 的直线总距离（米），pois 每项包含 longitude, latitude"""
    if len(pois) < 2:
        return 0
    total = 0.0
    for i in range(len(pois)-1):
        lon1, lat1 = pois[i]['longitude'], pois[i]['latitude']
        lon2, lat2 = pois[i+1]['longitude'], pois[i+1]['latitude']
        total += haversine(lon1, lat1, lon2, lat2)
    return round(total, 2)
