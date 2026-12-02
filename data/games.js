// 日日暖暖中途貓窩 — 小遊戲
//
// 遊戲本身不放在官網裡（Godot 匯出的檔案一個就十幾 MB，會把官網拖垮），
// 官網只放一張圖和一個連結，點了開新分頁直接玩。
// 遊戲繼續放在它自己的 GitHub Pages，改版不用動官網。
//
// 新增一款遊戲：複製一段，改欄位，把封面圖放進 images/ 就好。
//
// type 決定放在哪一區（2026-12-01 起分兩區）：
//   "light" ⚡ 隨手玩：檔案小、點開就能玩（放上面）
//   "big"   🎮 大型冒險：Godot 這類要先下載的（放下面，會提醒連 Wi-Fi）
//   沒寫 type 當成 light。某一區沒有遊戲時，那一區自動不顯示。

window.GAMES_DATA = {
  "_最後更新": "2026-12-01",

  "games": [
    {
      "id": "cat-petting",
      "name": "擼貓拆彈",
      "desc": "按住摸貓，進綠區就放手！有三種難度、能收集稱號。太早放主子嫌你敷衍，太晚放小心被咬，主子都是貓窩裡的真實貓咪。",
      "type": "light",
      "url": "https://jueyi0206.github.io/cat-petting/",
      "cover": "game-cat-petting.jpg",
      "counter": "https://script.google.com/macros/s/AKfycbyzDxbJUanaNFuFRe_EjE_khZK5ifcc5U4jEZNfVmnYIOwdjYJeS1Sc8DzZwCF0UlDi/exec",
      "note": "※ 這只是遊戲，貓咪在遊戲裡的反應不代表牠們真實的性格。"
    },
    {
      "id": "cat-pinball",
      "name": "貓貓保衛戰",
      "desc": "用左右貓爪把毛線球彈上去，打跑來偷罐頭的壞蛋！共三關，手機和電腦都能直接點開玩。",
      "type": "big",
      "url": "https://jueyi0206.github.io/cat-pinball/",
      "cover": "game-cat-pinball.jpg"
    },
    {
      "id": "antarctic-cats",
      "name": "南極大冒險",
      "desc": "帶著三隻貓衝過冰原，撿魚罐頭、插旗子、閃冰洞！共四關，手機和電腦都能直接點開玩。",
      "type": "big",
      "url": "https://jueyi0206.github.io/antarctic-cats/",
      "cover": "game-antarctic-cats.jpg"
    }
  ]
};
