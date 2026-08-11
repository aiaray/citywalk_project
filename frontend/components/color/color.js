// components/color/color.js
Component({

  /**
   * 组件的属性列表
   */
  properties: {

  },

  
  options:{
        pureDataPattern:/^_/
},

  /**
   * 组件的初始数据
   */
  data: {
    _rgb:{
        r:0,
        g:0,
        b:0
    },

    FullColor:"0,0,0"

  },

  /**
   * 组件的方法列表
   */
  methods: {
      /* 增大按钮函数 */
    plusR(){
          this.setData({
              '_rgb.r':this.data._rgb.r +5 >255 ?255:this.data._rgb.r+5
          })
      },
      plusG(){
        this.setData({
            '_rgb.g':this.data._rgb.g +5 >255 ?255:this.data._rgb.g+5
        })
    },
    plusB(){
        this.setData({
            '_rgb.b':this.data._rgb.b +5 >255 ?255:this.data._rgb.b+5
        })
    },

    /* 减小按钮函数 */
    reduceR(){
        this.setData({
            '_rgb.r':this.data._rgb.r -5 <0 ?0:this.data._rgb.r-5
        })
    },
    reduceG(){
      this.setData({
          '_rgb.g':this.data._rgb.g -5 <0 ?0:this.data._rgb.g-5
      })
  },
  reduceB(){
      this.setData({
          '_rgb.b':this.data._rgb.b -5 <0 ?0:this.data._rgb.b-5
      })
  },

/* 随机颜色生成方法 */
  _randomcolor(){
      this.setData({
          _rgb:{
              r: Math.floor(Math.random()*51)*5,
              g: Math.floor(Math.random()*51)*5,
              b: Math.floor(Math.random()*51)*5
          }
      })
  }


  },
    observers:{
        '_rgb.r, _rgb.g, _rgb.b' : function(r,g,b){
            this.setData({
                FullColor: `${r}, ${g}, ${b}`
            })
        }
    },
pageLifetimes:{
    show: function(){
        this._randomcolor()
    }
}
})