// pages/setup/setup.js
Page({

  /**
   * 页面的初始数据
   */
  data: {
    refreshing: false // 新增刷新状态

  },

  /**
   * 生命周期函数--监听页面加载
   */
  onLoad(options) {

  },

  /**
   * 生命周期函数--监听页面初次渲染完成
   */
  onReady() {

  },

  /**
   * 生命周期函数--监听页面显示
   */
  onShow() {

  },

  /**
   * 生命周期函数--监听页面隐藏
   */
  onHide() {

  },

  /**
   * 生命周期函数--监听页面卸载
   */
  onUnload() {

  },

  /**
   * 页面相关事件处理函数--监听用户下拉动作
   */
  // 监听用户下拉动作
  onPullDownRefresh: function() {
    this.setData({ refreshing: true });
    
    // 模拟加载数据（实际项目中替换为真实数据请求）
    setTimeout(() => {
      this.setData({ refreshing: false });
      wx.stopPullDownRefresh(); // 停止下拉刷新动画
    }, 1500); // 1.5秒后自动消失
  },

  /**
   * 页面上拉触底事件的处理函数
   */
  onReachBottom() {

  },

  /**
   * 用户点击右上角分享
   */
  onShareAppMessage() {

  }
})