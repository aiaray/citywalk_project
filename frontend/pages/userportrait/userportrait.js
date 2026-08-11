Page({
    data: {
      questions: [
        {
          id: "q1",
          type: "single",
          title: "您的年龄段？",
          layout: "row",
          options: [
            { value: "under18", label: "18岁以下" },
            { value: "18to25", label: "18-25岁" },
            { value: "26to35", label: "26-35岁" },
            { value: "36to44", label: "36-44岁" },
            { value: "45older", label: "45岁以上" }
          ]
        },
        {
          id: "q2",
          type: "multi",
          title: "您出行的主要目的？（可多选）",
          layout: "col",
          maxSelect: 5,
          options: [
            { value: "nature",  label: "自然休闲型" },
            { value: "history", label: "历史文化型" },
            { value: "art",     label: "艺术潮流型" },
            { value: "food",    label: "美食体验型" },
            { value: "social",  label: "社交娱乐型" }
          ]
        },
        {
          id: "q3",
          type: "single",
          title: "您偏向哪种活动时长？",
          layout: "col",
          options: [
            { value: "30min", label: "30分钟以内" },
            { value: "1h",    label: "1小时左右" },
            { value: "23h",   label: "2-3小时" },
            { value: "half",  label: "半天" },
            { value: "day",   label: "全天" }
          ]
        },
        {
          id: "q4",
          type: "single",
          title: "您偏好人流量多的地方还是安静小众的地方？",
          layout: "col",
          options: [
            { value: 0, label: "非常安静" },
            { value: 1, label: "偏安静" },
            { value: 2, label: "中等" },
            { value: 3, label: "偏热闹" },
            { value: 4, label: "非常热闹" }
          ]
        },
        {
          id: "q5",
          type: "multi",
          title: "您平常获取CityWalk信息的渠道？（可多选）",
          layout: "col",
          maxSelect: 5,
          options: [
            { value: 0, label: "小红书/微博推荐" },
            { value: 1, label: "地图导航APP" },
            { value: 2, label: "朋友口碑推荐" },
            { value: 3, label: "美食/文创社区" },
            { value: 4, label: "随机探索/即兴决定" }
          ]
        }
      ],
      answers: {},
      subQuestions: [] // 最后动态出现
    },
  
    onLoad() {
      this.qIndex = {};
      (this.data.questions || []).forEach(q => { this.qIndex[q.id] = q; });
    },
  
    onSingleTap(e) {
      const { qid, value } = e.currentTarget.dataset;
      this.setData({ [`answers.${qid}`]: value });
    },
  
    onMultiTap(e) {
      const { qid, value } = e.currentTarget.dataset;
      let arr = (this.data.answers[qid] || []).slice();
      const idx = arr.indexOf(value);
      if (idx === -1) arr.push(value);
      else arr.splice(idx, 1);
      this.setData({ [`answers.${qid}`]: arr }, () => {
        if (qid === "q2") this.updateSubQuestions(arr);
      });
    },
  
    onRatingChange(e) {
      const { qid, idx } = e.currentTarget.dataset;
      const score = e.detail.value;
      let scores = this.data.answers[qid] || Array(this.data.subQuestions.find(q => q.id === qid).options.length).fill(0);
      scores[idx] = score;
      this.setData({ [`answers.${qid}`]: scores });
    },
  
    // 只在问卷最后加子类打分题
    updateSubQuestions(selected) {
      const map = {
        "nature":  ["公园漫步","湖边休闲","城市绿道"],
        "history": ["历史建筑","博物馆","古街区"],
        "art":     ["艺术展览","潮流街区","创意市集"],
        "food":    ["美食街","餐饮探索","特色小吃"],
        "social":  ["聚会","朋友小聚","热门景点拍照"]
      };
  
      const subs = (selected || []).map(val => ({
        id: `sub_${val}`,
        type: "rating",
        title: `请为 ${this.qIndex.q2.options.find(o => o.value === val).label} 子类活动打分（0-10）`,
        layout: "col",
        options: map[val].map((label, i) => ({ value: i, label }))
      }));
  
      this.setData({ subQuestions: subs });
    },
   /*  https://citywalk-backend-1.onrender.com */
    onSubmit() {
      const payload = { ...this.data.answers };
      wx.request({
        url: "http://100.80.14.120:5000/profile",
        method: "POST",
        header: { "content-type": "application/json" },
        data: JSON.stringify({ answers: payload }),
        success: (res) => {
          if (res.data && res.data.success) {
            wx.setStorageSync('USER_PROFILE_V1', res.data.tags);
            wx.showToast({ title: `画像：${res.data.tags.primary}`, icon: "success" });
            wx.navigateBack();
          } else {
            wx.showToast({ title: "提交失败", icon: "error" });
          }
        },
        fail: () => wx.showToast({ title: "网络错误", icon: "error" })
      });
    }
  });
  