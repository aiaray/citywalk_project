// utils/profile.js
const STORAGE_KEYS = {
    USER_PROFILE: 'USER_PROFILE_V1'
  };
  
  // === 兜底：未设置画像 ===
  function fallbackDeriveTags(answers) {
    return {
      primary: "未设置画像",
      all: ["未设置画像"]
    };
  }
  
  function getUserProfile() {
    try {
      const data = wx.getStorageSync(STORAGE_KEYS.USER_PROFILE);
      return data || null;
    } catch (e) {
      return null;
    }
  }
  
  function setUserProfile(profile) {
    try {
      wx.setStorageSync(STORAGE_KEYS.USER_PROFILE, profile);
      return true;
    } catch (e) {
      return false;
    }
  }
  
  function clearUserProfile() {
    try {
      wx.removeStorageSync(STORAGE_KEYS.USER_PROFILE);
    } catch (e) {}
  }
  
  // 修改点：优先取 primary，没有就返回“未设置画像”
  function getUserTagsStringSafe() {
    const p = getUserProfile();
    if (p && p.primary) {
      return p.primary;
    }
    return '未设置画像';
  }
  
  module.exports = {
    STORAGE_KEYS,
    fallbackDeriveTags,
    getUserProfile,
    setUserProfile,
    clearUserProfile,
    getUserTagsStringSafe
  };
  