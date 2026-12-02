from mca_reader import Region
import numpy as np
import pyqtgraph as pg


world_img = np.load("world_img.npy")
app = pg.mkQApp()
view = pg.ImageView()
view.setImage(world_img.transpose(1,0,2))
view.show()
app.exec()