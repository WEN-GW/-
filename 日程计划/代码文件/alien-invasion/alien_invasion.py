import sys
# 导入整个模块整体引入，之后可以用【模块名.成员】来访问它的内容
import pygame

from settings import Settings  # 从setting文件里面 把Setting取出来，导入当前文件   之后直接写Settings
from ship import Ship

# 定义主程序类  初始化游戏并创建游戏资源
class AlienInvasion:
    def __init__(self):
        pygame.init()
        self.clock = pygame.time.Clock()
        self.settings = Settings()

        self.screen = pygame.display.set_mode(
            (self.settings.screen_width, self.settings.screen_height)
        )
        self.screen = pygame.display.set_mode((1200, 800))
        pygame.display.set_caption("Alien Invasion")
        
        self.ship = Ship(self)

        self.bg_color = (230, 230, 230)   




# 游戏主循环 控制游戏整体流程 开始到结束
    def run_game(self):
        while True:
            self._check_events()
            


    def _check_events(self):
        
        
        for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key ==pygame.K_RIGHT:
                        #向右移动飞船
                        self.ship.rect.x += 1

            
            
            # self.scrren.fill(self.settgings.dg_color)


        self.screen.fill(self.bg_color)

        self.ship.blitme()

        pygame.display.flip()
        self.clock.tick(60)




# 创建游戏实例并运行
# def __init__(self):
#     pygame.init()
#     self.clock = pygame.time.Clock()



if __name__ == '__main__':
    ai = AlienInvasion()
    ai.run_game()




     