// pages/index/index.js
const { getUserTagsStringSafe } = require('../../utils/profile.js');

Page({
  data: {
    center: { longitude: 121.4737, latitude: 31.2304 },
    scale: 15,
    userInput: "",
    loading: false,
    errorMsg: "",
    panelVisible: false,
    panelHeightPx: 0, panelMinPx: 0, panelHalfPx: 0, panelMaxPx: 0,
    dragging: false, dragStartY: 0, dragStartH: 0,
    gapPx: 8, inputBottomPx: 20,
    sessionId: "",
    conversation: [],
    constraints: {},
    poi_sequence: [],
    markers: [],
    polyline: [],
    userTagsDisplay: "未设置画像"
  },

  onLoad() {
    const sys = wx.getSystemInfoSync();
    const rpx2px = sys.windowWidth / 750;
    const defaultInputBottom = Math.round(24 * rpx2px);
    const minH = Math.max(88, Math.round(sys.windowHeight * 0.12));
    const halfH = Math.round(sys.windowHeight * 0.60);
    const maxH = Math.round(sys.windowHeight * 0.90);
    this.setData({ panelMinPx: minH, panelHalfPx: halfH, panelMaxPx: maxH, inputBottomPx: defaultInputBottom });
  },

  onShow() {
    // 每次显示页面时刷新画像展示
    try {
      const tags = getUserTagsStringSafe();
      if (tags && tags.trim().length) {
       
        this.setData({ userTagsDisplay: tags });
      } else {
  
        this.setData({ userTagsDisplay: "未设置画像" });
      }
    } catch (e) {
      // 若出错则继续显示“未设置画像”
      this.setData({ userTagsDisplay: "未设置画像" });
    }
  },

  goProfile() {
    wx.navigateTo({ url: '/pages/profile/profile' });
  },

  onInput(e) {
    this.setData({ userInput: e.detail.value });
  },

  onSend() {
    const input = (this.data.userInput || "").trim();
    if (!input) return this.showError("请输入有效内容");
    if (!this.data.poi_sequence.length || !this.data.sessionId) {
      this.doPlan(input);
    } else {
      this.doChatModify(input);
    }
  },

  doPlan(input) {
 
    const userTags = (this.data.userTagsDisplay && this.data.userTagsDisplay !== "未设置画像") ? this.data.userTagsDisplay : "";
    this.setData({ loading: true, panelVisible: true, panelHeightPx: this.data.panelHalfPx, inputBottomPx: this.data.panelHalfPx + this.data.gapPx });

    wx.request({
      url: "http://100.80.14.120:5000/plan_route",
      method: "GET",
      data: { user_input: input, session_id: this.data.sessionId || "", user_tags: userTags },
      timeout: 180000,
      success: (res) => {
        if (res.statusCode === 200 && res.data && res.data.data) {
          const conv = res.data.conversation || [];
          this.applyServerPayload(res.data, input, conv);
        } else {
          this.showError(res.data?.error || `服务错误(${res.statusCode})`);
        }
      },
      fail: (err) => {
        console.error('request fail', err);
        this.showError('请求失败，请检查网络或服务器');
      },
      complete: () => this.setData({ loading: false, userInput: "" })
    });
  },

  doChatModify(input) {
    const userTags = (this.data.userTagsDisplay && this.data.userTagsDisplay !== "未设置画像") ? this.data.userTagsDisplay : "";
    this.setData({ loading: true });

    wx.request({
      url: "http://100.80.14.120:5000/chat_route",
      method: "POST",
      header: { "content-type": "application/json" },
      data: JSON.stringify({ session_id: this.data.sessionId, user_input: input, user_tags: userTags }),
      timeout: 180000,
      success: (res) => {
        if (res.statusCode === 200 && res.data && res.data.data) {
          const conv = res.data.conversation || [];
          this.applyServerPayload(res.data, input, conv);
          const nh = Math.max(this.data.panelHeightPx, this.data.panelHalfPx);
          this.setData({ panelVisible: true, panelHeightPx: nh, inputBottomPx: nh + this.data.gapPx });
        } else {
          this.showError(res.data?.error || `服务错误(${res.statusCode})`);
        }
      },
      fail: (err) => {
        console.error('request fail', err);
        this.showError('请求失败，请检查网络或服务器');
      },
      complete: () => this.setData({ loading: false, userInput: "" })
    });
  },

  applyServerPayload(resBody, userMsg, convFromServer) {
    const payload = resBody.data || {};
    const sessionId = resBody.session_id || this.data.sessionId;

    const poi_sequence = (payload.pois || []).map((p, idx) => ({
      name: p.name,
      address: p.address || "",
      coordinates: [p.longitude, p.latitude],
      order: idx + 1,
      type: p.type || "",
      reason: p.reason || "",
      time: p.time || ""
    }));

    const constraints = payload.constraints || {};

    const markers = poi_sequence.map((p, idx) => ({
      id: idx + 1,
      longitude: Number(p.coordinates[0]),
      latitude: Number(p.coordinates[1]),
      width: 32,
      height: 32,
      label: { content: String(idx + 1), color: "#ffffff", bgColor: "#3498db", padding: 6, borderRadius: 16 }
    }));

    let polyline = [];
    if (payload.path && Array.isArray(payload.path) && payload.path.length > 0) {
      const points = payload.path.map(pt => {
        if (Array.isArray(pt) && pt.length >= 2) {
          return { longitude: Number(pt[0]), latitude: Number(pt[1]) };
        } else if (pt && typeof pt === 'object' && ('longitude' in pt || 'lat' in pt || 'latitude' in pt)) {
          return { longitude: Number(pt.longitude || pt.lng || pt[0] || 0), latitude: Number(pt.latitude || pt.lat || pt[1] || 0) };
        } else {
          return null;
        }
      }).filter(p => p && !isNaN(p.longitude) && !isNaN(p.latitude));

      if (points.length > 1) {
        polyline = [{ points, color: "#3498db", width: 6 }];
      }
    }

    if (!polyline.length) {
      const polyPts = poi_sequence.map(p => ({ longitude: p.coordinates[0], latitude: p.coordinates[1] }));
      polyline = polyPts.length > 1 ? [{ points: polyPts, color: "#3498db", width: 6 }] : [];
    }

    let conversation = convFromServer || this.data.conversation || [];
    if ((!conversation || !conversation.length) && userMsg) {
      conversation = (this.data.conversation || []).slice();
      conversation.push({ role: "user", content: userMsg, ts: Date.now() });
      conversation.push({ role: "assistant", content: "已为你更新路线", ts: Date.now() + 10 });
    }

    this.setData({ sessionId, conversation, poi_sequence, constraints, markers, polyline }, () => {
      if (markers.length) {
        this.mapContext = this.mapContext || wx.createMapContext('map', this);
        try {
          this.mapContext.includePoints({
            padding: [60, 60, 160, 60],
            points: markers.map(m => ({ latitude: m.latitude, longitude: m.longitude }))
          });
        } catch (e) {
          this.setData({ center: { longitude: markers[0].longitude, latitude: markers[0].latitude }, scale: 15 });
        }
      }
    });
  },

  onDragStart(e) {
    if (!this.data.panelVisible) return;
    const y = e.touches && e.touches[0] ? e.touches[0].clientY : 0;
    this.setData({ dragging: true, dragStartY: y, dragStartH: this.data.panelHeightPx });
  },
  onDragMove(e) {
    if (!this.data.dragging) return;
    const y = e.touches && e.touches[0] ? e.touches[0].clientY : 0;
    const delta = this.data.dragStartY - y;
    let nh = this.data.dragStartH + delta;
    nh = Math.max(this.data.panelMinPx, Math.min(this.data.panelMaxPx, nh));
    this.setData({ panelHeightPx: nh, inputBottomPx: nh + this.data.gapPx });
  },
  onDragEnd() {
    if (!this.data.dragging) return;
    const h = this.data.panelHeightPx;
    const { panelMinPx, panelHalfPx, panelMaxPx } = this.data;
    const dMin = Math.abs(h - panelMinPx), dHalf = Math.abs(h - panelHalfPx), dMax = Math.abs(h - panelMaxPx);
    let target = panelHalfPx;
    if (dMin <= dHalf && dMin <= dMax) target = panelMinPx;
    else if (dMax <= dHalf && dMax <= dMin) target = panelMaxPx;
    this.setData({ dragging: false, panelHeightPx: target, inputBottomPx: target + this.data.gapPx });
  },

  focusOnMarker(e) {
    const idx = Number(e.currentTarget.dataset.index || 0);
    const m = this.data.markers[idx];
    if (!m) return;
    this.mapContext = this.mapContext || wx.createMapContext('map', this);
    this.mapContext.moveToLocation({ latitude: m.latitude, longitude: m.longitude });
    this.setData({ center: { longitude: m.longitude, latitude: m.latitude }, scale: 17 });
  },

  onMapTap() {},

  showError(msg) { this.setData({ errorMsg: msg }); setTimeout(() => this.setData({ errorMsg: "" }), 3500); }

});



/* 
    第三页内容是否需要保留（路线储存、调用历史路线）
    是否需要强制用户问卷题目全部完成才能提交（要么第一次进入小程序时不填，要么填完提交更新用户画像）
    添加 路线/对话 清零功能
*/
/* 1.科学化（为什么）
 2.小众景点（模糊搜素）
 3.雷达图（不同形状对用户进行分类）
 4.抓眼球（交互）
 小程序上线
 */