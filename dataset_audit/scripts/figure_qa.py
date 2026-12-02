from common import ROOT
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axes=plt.subplots(4,2,figsize=(18,24))
for ax,p in zip(axes.flat,sorted((ROOT/'figures').glob('*.png'))):
 ax.imshow(plt.imread(p));ax.axis('off');ax.set_title(p.name,fontsize=10)
fig.tight_layout();p=ROOT/'private'/'figure_contact_sheet.png';p.parent.mkdir(exist_ok=True);fig.savefig(p,dpi=100);plt.close(fig)
