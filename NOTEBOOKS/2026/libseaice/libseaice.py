"""My SEA ICE tools.

A collection of tools I often use when analysing sea-ice model
outputs (NEMO based).
"""

# =====================================================================
# IMPORTS
# =====================================================================

# --- standard libraries ---
import os, sys
import copy

# --- numerics / data ---
import numpy as np
from scipy import stats
import xarray as xr
import pandas as pd

# --- plotting: cartopy ---
import cartopy
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from cartopy.mpl.gridliner import LONGITUDE_FORMATTER, LATITUDE_FORMATTER

# --- plotting: matplotlib ---
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import matplotlib.colors as mcolors
import matplotlib.dates as mdates
import matplotlib.ticker as mticker
from matplotlib.colors import from_levels_and_colors
from matplotlib.patches import FancyBboxPatch
import matplotlib.patches as patches
from matplotlib.lines import Line2D
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

# --- colormaps ---
import cmocean                    # registers the "cmo.*" colormaps
import cmcrameri.cm as cmc        # registers the "cmc.*" colormaps


# =====================================================================
# EXAMPLE / ENTRY POINT (kept for reference)
# =====================================================================

def main():
    # NOTE (known issue, left as-is): Fpltgridparamdefaults and FpltGLO are
    # not defined in this module, so main() cannot run as-is.
    print('Create example map (global) without any data.')
    #set default grid parameters before plotting
    gridparam = Fpltgridparamdefaults(reg='GLO')
    print('- gridparam')
    print(gridparam)
    # plot
    outo = FpltGLO(0,pltgridparam=gridparam,ty='DIFF',saveo=True,pltshow=False)



# =====================================================================
# FILE DISCOVERY & LOADING
# =====================================================================

def Ffindinputexpe(prefix,exp,freq,fitype='icemod',diribase="/lustre/fsstor/projects/rech/cli/regi915/NEMO/NANUK4/",mb="",suffix=".nc*"):
    """Find input experiment files.
    
    Parameters:
    - prefix (str): Prefix for experiment files.
    - exp (str): Experiment name.
    - freq (str): Frequency of the experiment.
    - fitype (str): File type ('icemod', 'grid_T', 'ABL').
    - diribase (str): Base directory for experiment files.
    
    Returns:
    tuple: Tuple containing directory and filename patterns.
    """
    allfiles=mb+prefix+exp+"_"+freq+"_*_"+fitype+suffix
    diri = diribase+prefix+exp+"-S/*/"
    return diri,allfiles 


def Ffindij(dirigrid,lonval, latval):
    """Finds i, j coordinates nearest to latitude and longitude values.
    
    Parameters:
    - dirigrid (str): grid files where to read nav_lon nav_lat.
    - latval (float): latitude value requested.
    - lonval (float): longitude value requested.
    
    Returns:
    tuple: Tuple of integers (i, j).
    """
    lat = xr.open_dataset(dirigrid+'mesh_hgr.nc')['nav_lat']
    lon = xr.open_dataset(dirigrid+'mesh_hgr.nc')['nav_lon']     

    # Find the index of the grid point nearest a specific lat/lon.   
    abslat = np.abs(lat-latval)
    abslon = np.abs(lon-lonval)
    c = np.maximum(abslon, abslat)

    ([j], [i]) = np.where(c == np.min(c))
    
    return i,j


def Fstrmb(ie):
    """ Reads an integer between 1-1000 and returns a string with 3, 2 or 1 zeroes before int so that there are 4 characters in total.
            
        Parameters:
        - ie (int): integer between 1-1000
        
        Returns:
        str: name with 3 zeroes before integer.
        """
    if ie<10:
        ena = "000"+str(ie)
    elif ((ie>9)&(ie<100)):
        ena = "00"+str(ie)
    elif ((ie>99)&(ie<1000)):
        ena= "0"+str(ie)
    else:
        ena= str(ie)
    return ena


def FCddef(nbexp,rheol='EVP',frc='BBM',Cddefault=0):
    """Drag coefficient Cd (in 1e-3) of a given experiment.

    Hard-coded lookup table of the sensitivity experiments, keyed by
    experiment number `nbexp`, rheology `rheol` ('EVP'/'BBM') and forcing
    `frc`. Pass a non-zero `Cddefault` to bypass the table. Raises
    ValueError for unknown combinations.
    """
    error_msg2 = "Error: this experiment should not exist ! Check again"
    if Cddefault!=0:
        Cd = Cddefault
    else:
        if nbexp=="600":
            Cd=1.2
        elif nbexp=="701":
            Cd=1.4
        elif nbexp=="702":
            Cd=2
        elif nbexp=="801":
            if rheol=="EVP":
                Cd=1.4
            else:
                Cd=2
        elif nbexp=="802":
            if rheol=="BBM":
                Cd=1.4
            else:
                raise ValueError(error_msg2)
        elif ((nbexp=="903") or (nbexp=="")):
            if rheol=="EVP":
                Cd=1.4
            else:
                Cd=2
        elif nbexp=="904":
            if rheol=="BBM":
                Cd=1.4
        elif ((nbexp=="114")|(nbexp=="014")|(nbexp=="214")):
            Cd=1.4
        elif ((nbexp=="014")&(rheol=="EVP")):
            Cd=1.85
        elif ((nbexp=="000") | (nbexp=="101") | (nbexp=="102") | (nbexp=="100") | (nbexp=="103") | (nbexp=="104") | (nbexp=="105") | (nbexp=="203") | (nbexp=="204") | (nbexp=="205")| (nbexp=="202") | (nbexp=="302")| (nbexp=="502") | (nbexp=="602") | (nbexp=="118")  | (nbexp=="218")| (nbexp=="318")| (nbexp=="906")| (nbexp=="907") ) :
            if ( (rheol=="BBM") | (rheol=="BB") ):
                Cd=1.85
            else:
                raise ValueError(error_msg2)
        elif ((nbexp=="030") | (nbexp=="130") | (nbexp=="230")):
            Cd=3.0
        elif nbexp=="120":
            Cd=2.0
        elif ((nbexp=="121") | (nbexp=="021")|(nbexp=="221")|(nbexp=="321")|(nbexp=="421")|(nbexp=="521")|(nbexp=="621")|(nbexp=="721")|(nbexp=="821")|(nbexp=="921")|(nbexp=="022") |(nbexp=="122")|(nbexp=="222")):
            Cd=2.1
        elif nbexp=="011":
            Cd=1.1
        elif nbexp=="012":
            Cd=1.2
        elif nbexp=="020":
            Cd=2.0
        elif ((nbexp=="016")| (nbexp=="116")|(nbexp=="216")|(nbexp=="316")|(nbexp=="416")|(nbexp=="516")|(nbexp=="616")|(nbexp=="716")|(nbexp=="816")|(nbexp=="916")|(nbexp=="016")):
            Cd=1.6
        else:
            error_msg = "Error: unknown Cd value. Please specify as Cddefault=X with X a non zero value)"
            raise ValueError(error_msg)

    
            
    return Cd


def sim_files(sim, freq, kind, *, diri, sims, dates="*_*", chunk="*", ext="nc4"):
    """Sorted list of file paths for one simulation.

    Matches both file layouts:
      NANUK4-{tag}_{freq}_{dates}_{kind}.{ext}                        (one big file)
      NANUK4-{tag}_{freq}_{start}_{end}_{kind}_{chunk}-{chunk}.{ext}  (daily chunks)

    sim   : key of the `sims` dict (short label, e.g. 'TBLK')
    freq  : frequency tag in the file name ('1h', '1d', ...)
    kind  : file-type tag ('icemod', 'ABL', 'gridT', ...)
    dates : glob for the {start}_{end} date tokens of the whole simulation
            (e.g. '1997*_*'); irrelevant for one-file layouts.
    chunk : glob for the per-file chunk dates of daily files
            (e.g. '201301*' selects all files from Jan 2013).
    ext   : file extension

    Usage:
        >>> files = li.sim_files(sim, "1h", "icemod", diri=diri, sims=sims)
        >>> files_jan = li.sim_files(sim, "1h", "icemod", diri=diri, sims=sims, chunk="201301*")

    """
    subdir, tag = sims[sim]
    pattern = f"NANUK4-{tag}_{freq}_{dates}_{kind}_{chunk}-{chunk}.{ext}"
    files = sorted((diri / subdir).glob(pattern))
    if not files:   # fall back to the one-big-file layout
        files = sorted((diri / subdir).glob(f"NANUK4-{tag}_{freq}_{dates}_{kind}.{ext}"))
    return files


def open_sim(sim, freq, kind, *, diri, sims, dates="*_*", chunk="*"):
    """Open all output files of one simulation as one lazy xarray Dataset.

    Wraps sim_files() + xr.open_mfdataset(combine='by_coords', chunks time 24,
    parallel, decode_times). Raises FileNotFoundError if nothing matches.
    `chunk` selects daily-file chunk dates, e.g. '201301*'.

    Usage:
        >>> ds = li.open_sim(sim, "1h", "icemod", diri=diri, sims=sims, chunk="201301*")

    """
    files = sim_files(sim, freq, kind, diri=diri, sims=sims, dates=dates, chunk=chunk)
    if not files:
        raise FileNotFoundError(f"{sim}: no {kind} {freq} file in {diri / sims[sim][0]}")
    return xr.open_mfdataset(
        files,
        combine="by_coords",
        chunks={"time_counter": 24},   # lazy / dask
        parallel=True,
        decode_times=True,
    )
# NOTE: open_all() and sim_expname() (original notebook) were unused -> dropped.


class expe:
    """One NEMO sea-ice experiment: file paths and attributes, plus the
    loaded datasets (datice, datoce, databl, meshmask) and plotting helpers.
    """

    def __init__(self, diribase, frc,rheol,nb,loadall=False,loadice=False,loadoce=False,loadabl=False,prefix="NANUK4_ICE_ABL-",freq='1d',d1='',d2='',loadmeshmask=True,dirigrid='/lustre/fsstor/projects/rech/cli/regi915/NEMO/NANUK4/NANUK4.L31-I/',mafi="mesh_mask_NANUK4_L31_4.2.nc",Cddefault=0,mb="",suffix=".nc*",start_time=None, end_time=None):
        """Initialize the expe class.

        Parameters:
        - diribase (str): Base directory for experiment files.
        - frc (str): Forcing description.
        - rheol (str): Rheology description.
        - nb (str): Experiment number description.
        - loadall (bool): Whether to load all data.
        - loadice (bool): Whether to load ice data.
        - loadoce (bool): Whether to load ocean data.
        - loadabl (bool): Whether to load ABL data.
        - prefix (str): Prefix for experiment files.
        - freq (str): Frequency of the experiment.
        - d1 (str): Start date for data selection.
        - d2 (str): End date for data selection.
        - loadmeshmask (bool): Whether to load the mesh mask.
        - dirigrid (str): Directory for grid files.
        - mafi (str): Mesh mask filename.

        Returns:
        - An instance of the expe class.
        """
        self.diribase = diribase
        self.prefix = prefix
        self.suffix = suffix
        self.namexp  = frc+rheol+nb
        self.frc  = frc
        self.rheol = rheol
        self.nbexp    = nb
        self.freq    = freq
        self.d1 = d1
        self.d2 = d2
        self.dirigrid = dirigrid
        self.Cd = FCddef(self.nbexp,self.rheol,self.frc,Cddefault)
        self.mb = mb
        
        print("===== preparing to load experiment: "+self.namexp)
        
        if loadall:
            loadice=True
            loadoce=True
            loadabl=True
            self.Floaddata(rice=loadice,roce=loadoce,rabl=loadabl,mb=mb,suffix=suffix,start_time=start_time, end_time=end_time)
        else:
            if (loadice):
                self.Floaddata(rice=loadice,roce=False,rabl=False,mb=mb,suffix=suffix,start_time=start_time, end_time=end_time)
            if (loadoce):
                self.Floaddata(rice=False,roce=loadoce,rabl=False,mb=mb,suffix=suffix,start_time=start_time, end_time=end_time)
            if (loadabl):
                self.Floaddata(rice=False,roce=False,rabl=loadabl,mb=mb,suffix=suffix,start_time=start_time, end_time=end_time)
            
        if loadmeshmask:
            self.Floadmask(mafi)
            
        
        
        
    def Floaddata(self,rice=True,roce=False,rabl=False,fityi='icemod',fityo='grid_T',fitya='ABL',mb="", suffix=".nc*", start_time=None, end_time=None):
        """Load data of the expe instance.

        Parameters:
        - self (instance of expe class)

        Returns:
        - Modified instance of the expe class.
        """

        def _clip_time(ds):
            if start_time or end_time:
                return ds.sel(time_counter=slice(start_time, end_time))
            return ds
        
        if rice:
            self.dirii,self.allfilesi = Ffindinputexpe(self.prefix,self.namexp,self.freq,fitype=fityi,diribase=self.diribase,mb=mb,suffix=suffix)
            print("Loading ice files : "+self.dirii+self.allfilesi)
            self.datice = xr.open_mfdataset(self.dirii+self.allfilesi,decode_times=True,engine='netcdf4')
            self.datice = _clip_time(self.datice)
            
            
        if roce:
            self.dirio,self.allfileso = Ffindinputexpe(self.prefix,self.namexp,self.freq,fitype=fityo,diribase=self.diribase,mb=mb,suffix=suffix)
            print("Loading oce files : "+self.dirio+self.allfileso)
            self.datoce = xr.open_mfdataset(self.dirio+self.allfileso,decode_times=True,engine='netcdf4')
            self.datoce = _clip_time(self.datoce)
            
            
        if rabl:
            self.diria,self.allfilesa = Ffindinputexpe(self.prefix,self.namexp,self.freq,fitype=fitya,diribase=self.diribase,mb=mb,suffix=suffix)
            print("Loading abl files : "+self.diria+self.allfilesa)
            self.databl = xr.open_mfdataset(self.diria+self.allfilesa,decode_times=True,engine='netcdf4')
            self.databl = _clip_time(self.databl)
            

        return self

    def Floadmask(self,mafi):
        """Load mesh mask.

        Parameters:
        - mafi (str): Mesh mask filename.

        Returns:
        - Modified instance of the expe class.
        """
        self.meshmask = xr.open_dataset(self.dirigrid+mafi,decode_times=True,engine='netcdf4')
        return self
        
        
    def Fplot(self,var2plt,it,ratio=True,var2pltref=0,pltshow=True,logo=True,pltsave=True,maskoce=False,threshmask=0.1,diro='./',ty='T',varty=1,alphalogo=0.3,dpifig=300,cbar=True,sicol='no',sicolwdth=2,pltzoom=False,x1=0,x2=0,x3=0,x4=0,rectcol='r',vmax=10,vmin=0,cblev=[0],cmapforced = "no",Lzoom=False,zoom=[0,0,0,0],textco='w',pltzone=False,distmask=0):
        """Plot map

        Parameters:
        - var2plt (str): Variable to plot.
        - it (int): Time index.
        - pltshow (bool): Whether to display the plot.
        - logo (bool): Whether to add Datlas logo.
        - pltsave (bool): Whether to save the plot.
        - ty (str): Type of data ('T', 'U', 'V', 'F').
        - varty (int): Variable type (1: ice, 2: ocean, 3: ABL).
        - alphalogo (float): Alpha value for logo.
        - dpifig (int): Resolution (dpi) of the saved plot.
        - cbar (bool): Whether to add a colorbar.
        - sicol (str): Color for sea ice contours.
        - pltzoom (bool): Whether to zoom the plot.
        - x1, x2, x3, x4 (int): Coordinates for zoomed area.
        - rectcol (str): Color for zoom rectangle.

        Returns:
        - fig1: Figure object.
        - ax: Axis object.
        - cs: Contour plot object.
        - cs2: Sea ice contour plot object.
        - cb: Colorbar object.
        """
        
        # get mask
        if ty=='U':
            mask = self.meshmask.umask[0,0,:,:]
        elif ty=='V':
            mask = self.meshmask.vmask[0,0,:,:]
        elif ty=='F':
            mask = self.meshmask.fmask[0,0,:,:]
        else:
            mask = self.meshmask.tmask[0,0,:,:]
            
        #  get ice contour from sea ice concentration
        varsice='siconc'
        icedat = self.datice[varsice].isel(time_counter=it).where(mask!=0)
        NT=self.datice.time_counter.size
        # data to plot 
        tdate=self.datice.time_counter.to_index()[it]

        
        
        # get data to plot (varty says if variable is to read from ice, oce or abl source)
        if varty==1:
            data2plot = self.datice[var2plt].isel(time_counter=it).where(mask!=0)
            # text label near colorbar
            tlabel=self.datice[var2plt].long_name+" ("+self.datice[var2plt].units+")"
        elif varty==2:
            data2plot = self.datoce[var2plt].isel(time_counter=it).where(mask!=0)
            # text label near colorbar
            tlabel=self.datoce[var2plt].long_name+" ("+self.datoce[var2plt].units+")"
        elif varty==3:
            data2plot = self.databl[var2plt].isel(time_counter=it).where(mask!=0)
            # text label near colorbar
            tlabel=self.databl[var2plt].long_name+" ("+self.databl[var2plt].units+")"
            
         # Apply mask if required
        if maskoce:
            data2plot = data2plot.where(icedat > threshmask,-999.)

        # plot title
        titleplt=self.frc[0:4]+"+"+self.rheol
        
        
        cmap,norm,cblev = Fsetcmapnorm(var2plt,vmin=vmin,vmax=vmax,cblev=cblev)

        if (cmapforced != "no"):
            cmap = copy.copy(cm.get_cmap(cmapforced))



        # main plot
        fig1,(ax) = plt.subplots(1, 1, figsize=[12, 12],facecolor='w')

        if Lzoom:
            gridinc=20   
            # name of plot to output
            namo="ZOOM_"+self.prefix+self.namexp+"_"+self.freq+"_"+var2plt+"_"+str(it).zfill(4)   
        else:
            gridinc=100
            # name of plot to output
            namo=self.prefix+self.namexp+"_"+self.freq+"_"+var2plt+"_"+str(it).zfill(4)       
        
            
        cs,ax = FplotmapSI_gp(fig1,ax,data2plot,cmap,norm,plto='tmp_plot',gridpts=True,gridptsgrid=True,gridinc=gridinc,gstyle='darkstyle')
        if sicol != "no":
            cs2   = ax.contour(icedat,alpha=0.9,colors=sicol,linestyles="-",linewidths=sicolwdth,levels=np.arange(threshmask,threshmask+0.01,threshmask))
        else:
            cs2 = None
             
        if Lzoom:    
            plt.xlim(zoom[0],zoom[1])
            plt.ylim(zoom[2],zoom[3])
            
            # add date on plot
            tcolordate=textco #"#848484"
            tsizedate=14
            #ax.annotate(tdate,xy=(260,460),xycoords='data', color=tcolordate,size=tsizedate)
            ax.annotate(tdate,xy=(110,480),xycoords='data', color=tcolordate,size=tsizedate)

            # add title exp
            #ax.annotate(titleplt,xy=(190,475),xycoords='data', color=tcolordate,size=tsizedate*1.3) 
            ax.annotate(titleplt,xy=(110,490),xycoords='data', color=tcolordate,size=tsizedate*1.3) 
            
            if pltzone:
                cs3   = ax.contour(distmask.tmask,alpha=0.7,colors='k',linestyles="--",linewidths=1.5,levels=np.arange(1.,2,1.5))
        else:
            # add date on plot
            tcolordate=textco #"#848484"
            tsizedate=14
            ax.annotate(tdate,xy=(15,550),xycoords='data', color=tcolordate,size=tsizedate)

            # add title exp
            ax.annotate(titleplt,xy=(15,520),xycoords='data', color=tcolordate,size=tsizedate*1.3)         

            # add Datlas logo
            if logo:
                FaddDatlasLogo(fig1,alpha=alphalogo)

            if pltzoom:
                rect = patches.Rectangle((x1, x2), x3, x4, linewidth=1, edgecolor=rectcol, facecolor='none',zorder=20)
                ax.add_patch(rect)
                
            if pltzone:
                cs3   = ax.contour(distmask.tmask,alpha=0.7,colors='k',linestyles="--",linewidths=1.5,levels=np.arange(1.,2,1.5))
        
        
        # add colorbar
        if cbar:
            cb = Fpltcolorbar(fig1,ax,var2plt,norm,cmap,cblev,tlabel,textco=textco,F4P=False)   

        if pltshow:
            plt.show()

        if pltsave:    
        # Save fig in png, resolution dpi    
            Fsaveplt(fig1,diro,namo,dpifig=dpifig)
            plt.close(fig1)

        if cs2 is not None:
            return fig1, ax, cs, cs2, cb
        else:
            return fig1, ax, cs, cb        


def Fload_experiments(experiments, diribase, prefix="NANUK4_ICE_ABL-", freq="1h", dirigrid=None,mb="",suffix=".nc*",start_time=None,end_time=None):
    """
    Load datasets for a list of experiment configurations.

    Parameters:
    experiments (list of dict): List of experiment configurations. Each dictionary should contain:
        - 'frc' (str): Forcing type (e.g., "ABL" or "BLK").
        - 'rheol' (str): Rheology type (e.g., "EVP" or "BBM").
        - 'nb' (str): Experiment number (e.g., "903" or "904").
        - 'loadice' (bool, optional): Whether to load ice data. Default is True.
        - 'loadoce' (bool, optional): Whether to load ocean data. Default is False.
        - 'loadall' (bool, optional): Whether to load all data. Default is False.
    diribase (str): Base directory for the datasets.
    prefix (str): Prefix for the dataset files. Default is "NANUK4_ICE_ABL-".
    freq (str): Frequency of the data. Default is "1h".
    dirigrid (str): Directory for the grid files.

    Returns:
    dict: Dictionary where keys are experiment names and values are the loaded datasets.

    Examples:
    --------
    experiments = [
        {"frc": "ABL", "rheol": "EVP", "nb": "903", "loadice": True, "loadoce": False, "loadall": True},
        {"frc": "BLK", "rheol": "EVP", "nb": "903", "loadice": True, "loadoce": True, "loadall": False},
        {"frc": "ABL", "rheol": "BBM", "nb": "903", "loadice": True, "loadoce": False, "loadall": True},
        {"frc": "BLK", "rheol": "BBM", "nb": "903", "loadice": True, "loadoce": True, "loadall": False},
        {"frc": "ABL", "rheol": "BBM", "nb": "904", "loadice": True, "loadoce": False, "loadall": True},
        {"frc": "BLK", "rheol": "BBM", "nb": "904", "loadice": True, "loadoce": True, "loadall": False}
    ]
    diribase = "/lustre/fsstor/projects/rech/cli/regi915/NEMO/NANUK4/"

    # Calling the function
    experiment_datasets = li.Fload_experiments(experiments, diribase)

    # Using the Dictionary of datasets:
    experiment_datasets["ABLEVP903"].datice
    """
    
    if dirigrid is None:
        dirigrid = "/lustre/fsstor/projects/rech/cli/regi915/NEMO/NANUK4/NANUK4.L31-I/"
    
    experiment_datasets = {}

    # Load all experiments
    for exp in experiments:
        exp_name = f"{exp['frc']}{exp['rheol']}{exp['nb']}"
        #print(f"Loading experiment: {exp_name}")
        experiment_datasets[exp_name] = expe(
            diribase,
            exp['frc'],
            exp['rheol'],
            exp['nb'],
            loadice=exp.get('loadice', True),
            loadoce=exp.get('loadoce', False),
            loadall=exp.get('loadall', False),
            prefix=prefix,
            suffix=suffix,
            freq=freq,
            dirigrid=dirigrid,
            mb = exp.get('mb', mb),
            start_time=start_time,
            end_time=end_time)
    
    return experiment_datasets


def Ffillnacorrection(dat):
    """Mask invalid points: values equal to 0 (and NaNs) become NaN.
    
    Parameters:
    - dat: Input data array.
    
    Returns:
    array: Data array with 0s and NaNs set to NaN.
    """
    dat = dat.where(dat!=0.,-9999.)
    dat = dat.fillna(-9999.)
    dat = dat.where(dat!=-9999.)
    return dat


# =====================================================================
# GRID & VECTORS
# =====================================================================

def corners(f):
    """Expand an F-point array (ny, nx) to T-cell corners (ny+1, nx+1).

    F(j, i) is the north-east corner of T cell (j, i); the missing south row
    and west column are filled by linear extrapolation.

    Usage:
        >>> lonc = li.corners(meshmask["glamf"].squeeze().values)   # -> (ny+1, nx+1)

    """
    c = np.empty((f.shape[0] + 1, f.shape[1] + 1), dtype=f.dtype)
    c[1:, 1:] = f
    c[0, 1:]  = 2 * f[0, :] - f[1, :]       # south edge
    c[1:, 0]  = 2 * f[:, 0] - f[:, 1]       # west edge
    c[0, 0]   = 2 * f[0, 0] - f[1, 1]
    return c


def Fcorners_from_T(lon, lat):
    """Cell corners (ny+1, nx+1) from T-point coords (ny, nx).

    Each corner is the mean of its 4 surrounding T points; longitudes are
    averaged circularly (dateline-safe), boundary rows/cols padded by edge
    replication (no wrap artifacts at the periodic edge or the fold).
    Use when the mesh mask file is not available; otherwise read glamf/gphif
    from the mask and expand with corners().

    Usage:
        >>> lonc, latc = li.Fcorners_from_T(grid["lon"], grid["lat"])

    """
    def cmean(a, b):
        return np.rad2deg(np.arctan2(np.sin(np.deg2rad(a)) + np.sin(np.deg2rad(b)),
                                     np.cos(np.deg2rad(a)) + np.cos(np.deg2rad(b))))
    lp, tp = np.pad(lon, 1, mode='edge'), np.pad(lat, 1, mode='edge')
    lonc = cmean(cmean(lp[:-1, :-1], lp[:-1, 1:]), cmean(lp[1:, :-1], lp[1:, 1:]))
    latc = 0.25 * (tp[:-1, :-1] + tp[:-1, 1:] + tp[1:, :-1] + tp[1:, 1:])
    return (lonc + 180) % 360 - 180, latc


def Fcompute_rotation_angles(meshmask):
    """
    Compute grid rotation angles (cosalpha, sinalpha) from meshmask glamt/gphit.
    Handles antimeridian wrapping.
    Returns cosalpha, sinalpha arrays of shape (ny, nx).
    """
    lont = meshmask['glamt'].values.squeeze()
    latt = meshmask['gphit'].values.squeeze()

    dlont = np.roll(lont, -1, axis=1) - np.roll(lont, 1, axis=1)
    dlatt = np.roll(latt, -1, axis=1) - np.roll(latt, 1, axis=1)

    # Fix antimeridian wrapping
    dlont = np.where(dlont >  180, dlont - 360, dlont)
    dlont = np.where(dlont < -180, dlont + 360, dlont)

    dlont_rad = np.deg2rad(dlont)
    dlatt_rad = np.deg2rad(dlatt)
    latt_rad  = np.deg2rad(latt)

    alpha    = np.arctan2(dlatt_rad, dlont_rad * np.cos(latt_rad))
    cosalpha = np.cos(alpha)
    sinalpha = np.sin(alpha)

    return cosalpha, sinalpha


def Frotate_vectors(u, v, cosalpha, sinalpha, direction='grid2geo'):
    """
    Rotate vector components between model grid and geographic coordinates.
    (Inspired from NEMO code: routine "angle" in geo2oce.F90)
    
    Parameters
    ----------
    u, v : np.ndarray
        Vector components to rotate
    cosalpha, sinalpha : np.ndarray
        Rotation angles from compute_rotation_angles_NEMO
    direction : str
        'grid2geo' : rotate from model grid (i,j) to geographic (East, North)
        'geo2grid' : rotate from geographic (East, North) to model grid (i,j)
    
    Returns
    -------
    u_rot, v_rot : np.ndarray
        Rotated vector components
    """
    if direction == 'grid2geo':
        u_rot = u * cosalpha - v * sinalpha
        v_rot = u * sinalpha + v * cosalpha

    elif direction == 'geo2grid':
        # inverse rotation: transpose of rotation matrix
        u_rot = u * cosalpha + v * sinalpha
        v_rot = -u * sinalpha + v * cosalpha
    else:
        raise ValueError(f"direction must be 'grid2geo' or 'geo2grid', got '{direction}'")
    
    return u_rot, v_rot


def Fprepare_vectors_for_quiver(lon2d, lat2d, u, v):
    """
    Apply cos(lat) correction and renormalization to vector components
    before passing to cartopy's ax.quiver with transform=ccrs.PlateCarree().
    
    This fixes the cartopy bug where quiver expects d(lon)/dt instead of
    eastward wind speed, causing wrong directions near the poles.

    Inspired by the discussions on this page: https://github.com/SciTools/cartopy/issues/1179
    
    Parameters
    ----------
    lon2d, lat2d : np.ndarray
        2D lon/lat arrays matching u and v
    u, v : np.ndarray
        Vector components in geographic (East, North) coordinates
    
    Returns
    -------
    u_fix, v_fix : np.ndarray
        Ready to pass directly to ax.quiver
    """
    cos_lat = np.cos(np.deg2rad(lat2d))
    mag     = np.sqrt(u**2 + v**2)
    u_fix   = u / cos_lat
    v_fix   = v
    mag_fix = np.where(mag > 0, np.sqrt(u_fix**2 + v_fix**2), 1)
    renorm  = np.where(mag_fix > 0, mag / mag_fix, 1)
    return u_fix * renorm, v_fix * renorm


def Fvector_grid(ds, uvar, vvar, tvar="siconc", tol=1e-3):
    """
    Classify which staggered grid each vector component lives on.

    Uses only coordinates inside `ds`, with the known T-point variable `tvar`
    as reference, so it is immune to mask-file mismatch, coordinate rounding
    or grid-origin shifts. The U/V references are derived from the T reference
    by half-cell averaging (U = east face, offset in i; V = north face, offset in
    j), with circular mean in longitude and boundary rows/cols excluded to
    avoid periodic/fold wrap artifacts.

    Returns (gu, gv), each in {'T', 'U', 'V', None}; prints the verdict.
    tol is the match tolerance in degrees: 1e-3 sits well above the ~1e-5
    rounding of nav_lon in the files and well below half a grid cell.

    Usage:
        >>> gu, gv = li.Fvector_grid(ds, "wnd_x", "wnd_y")   # e.g. ('T', 'T') or ('U', 'V')

    """
    def nav2d(var):
        da = ds[var]
        if "nav_lon" not in da.coords or "nav_lat" not in da.coords:
            return None
        lon = da.nav_lon.squeeze().values.astype(float)
        lat = da.nav_lat.squeeze().values.astype(float)
        while lon.ndim > 2:
            lon, lat = lon[0], lat[0]
        return (lon + 180) % 360 - 180, lat

    def circmean(a, b):
        return (np.rad2deg(np.arctan2(np.sin(np.deg2rad(a)) + np.sin(np.deg2rad(b)),
                                      np.cos(np.deg2rad(a)) + np.cos(np.deg2rad(b)))
                                      ) + 180) % 360 - 180

    def diffs(ll, ref):
        dlon = np.abs(((ll[0] - ref[0] + 180) % 360) - 180)
        dlat = np.abs(ll[1] - ref[1])
        for d in (dlon, dlat):          # exclude edges (periodic i-wrap, northern fold)
            d[0, :] = d[-1, :] = np.nan
            d[:, 0] = d[:, -1] = np.nan
        return float(np.nanmax(dlon)), float(np.nanmax(dlat))

    def match(ll, ref):
        if ll is None or ref is None or ll[0].shape != ref[0].shape:
            return False
        dlon, dlat = diffs(ll, ref)
        return dlon < tol and dlat < tol

    tref = nav2d(tvar)
    uref = vref = None
    if tref is not None:
        tl, tt = tref
        uref = (circmean(tl, np.roll(tl, -1, axis=1)), 0.5 * (tt + np.roll(tt, -1, axis=1)))
        vref = (circmean(tl, np.roll(tl, -1, axis=0)), 0.5 * (tt + np.roll(tt, -1, axis=0)))

    out = {}
    for key, var in (("u", uvar), ("v", vvar)):
        ll = nav2d(var)
        if ll is None:
            print(f"{var}: no nav_lon/nav_lat -> unknown"); out[key] = None
        elif match(ll, tref):   print(f"{var}: T"); out[key] = 'T'
        elif match(ll, uref):   print(f"{var}: U"); out[key] = 'U'
        elif match(ll, vref):   print(f"{var}: V"); out[key] = 'V'
        else:                   print(f"{var}: no T/U/V match"); out[key] = None
    return out["u"], out["v"]


def FinterpoT(ds, uvar, vvar, **kw):
    """True iff u is on a U point and v on a V point.

    Only then should the wind be averaged onto T points
    (u averaged in i, v in j). (T, T) -> False. Any mixed combo raises
    ValueError, since a single flag cannot express it.
    kwargs are passed to Fvector_grid (e.g. tvar, tol).

    Usage:
        >>> interpoT = li.FinterpoT(ds, "wnd_x", "wnd_y")   # True if the wind is on U/V points

    """
    gu, gv = Fvector_grid(ds, uvar, vvar, **kw)
    if (gu, gv) == ('U', 'V'): return True
    if (gu, gv) == ('T', 'T'): return False
    raise ValueError(f"unexpected grid combo u={gu}, v={gv} - check manually")


def get_timestep_rotvector(data, it, cosalpha, sinalpha, interpoT=False, direction='grid2geo'):
    """
    Extract one timestep of a vector field, mask land, optionally interpolate
    onto T points, and rotate to geographic (east/north) components.

    data : dict(u, v, tmask, lons, lats) where u/v are xarray DataArrays with a
           time_counter dim and lons/lats are the T-point coords the result is
           placed on (vecdata = dict(u=ice['wnd_x'], ...)).
    it   : time index.
    cosalpha, sinalpha : rotation angles at T points (Fcompute_rotation_angles).
    interpoT : True if u/v live on U/V points -> u averaged in i, v in j onto T
           via np.roll (note: the wrapped row/col at the domain edge / northern
           fold carries wrap-around values).
    direction: 'grid2geo' or 'geo2grid' (see Frotate_vectors).

    Returns dict(time, lons_s, lats_s, u_s, v_s, spd_s, spd); NaN on land.

    Usage:
        >>> vecdata = dict(u=ds["wnd_x"], v=ds["wnd_y"], tmask=grid["tmask"],
        ...                lons=grid["lon"], lats=grid["lat"])
        >>> step = li.get_timestep_rotvector(vecdata, it, grid["cosalpha"],
        ...                                  grid["sinalpha"], interpoT=True)

    """
    tmask  = data['tmask']
    lons   = data['lons']
    lats   = data['lats']

    u_mod = np.where(tmask > 0, data['u'].isel(time_counter=it).values, np.nan)
    v_mod = np.where(tmask > 0, data['v'].isel(time_counter=it).values, np.nan)

    if interpoT:
        # interpolate from U,V points to T point (C-grid)
        u_T = 0.5 * (u_mod + np.roll(u_mod, 1, axis=1))
        v_T = 0.5 * (v_mod + np.roll(v_mod, 1, axis=0))
    else:
        u_T = u_mod
        v_T = v_mod

    # grid -> geo
    u_geo, v_geo = Frotate_vectors(u_T, v_T, cosalpha, sinalpha, direction=direction)

    # magnitude
    spd = np.sqrt(u_geo**2 + v_geo**2)
    spd = np.where(tmask > 0, spd, np.nan)

    return dict(
        time   = data['u'].isel(time_counter=it).time_counter.values,
        lons_s = lons,
        lats_s = lats,
        u_s    = u_geo,
        v_s    = v_geo,
        spd_s  = spd,
        spd = spd
    )


def Fgrid_from_sim(ds, tvar="siconc", maskfile=None):
    """
    Build the plotting grid from a simulation dataset; mask file optional.

    lon, lat         : T-point coords from nav_lon/nav_lat of `tvar` (reduced to
                       2D) - always consistent with the data shape/ordering.
    tmask            : land/sea mask, 2D. From the mask file if given (tmaskutil >
                       tmask > bathymetry>0), else from ds (tmaskutil > tmask >
                       ~NaN of tvar).
    lonc, latc       : cell corners for pcolormesh(shading='flat') - from
                       glamf/gphif of the mask file if given, else Fcorners_from_T.
    cosalpha, sinalpha : rotation angles at the T points, for Frotate_vectors.

    Returns dict(lon, lat, lonc, latc, tmask, cosalpha, sinalpha).

    Usage:
        >>> grid = li.Fgrid_from_sim(ds, maskfile=maskfile)

    """
    lon = ds[tvar].nav_lon.squeeze().values.astype(float)
    lat = ds[tvar].nav_lat.squeeze().values.astype(float)
    while lon.ndim > 2:
        lon, lat = lon[0], lat[0]

    if maskfile is not None:
        g = xr.open_dataset(maskfile)
        if "tmaskutil" in g:   tmask = np.asarray(g["tmaskutil"].squeeze())
        elif "tmask" in g:     tmask = np.asarray(g["tmask"].squeeze())
        else:                  tmask = (g["bathy_metry"].squeeze() > 0).astype(float)
        lonc = corners(g["glamf"].squeeze().values)   # helper above
        latc = corners(g["gphif"].squeeze().values)
    else:
        if "tmaskutil" in ds:  tmask = np.asarray(ds["tmaskutil"].squeeze())
        elif "tmask" in ds:    tmask = np.asarray(ds["tmask"].squeeze())
        else:
            v0 = ds[tvar]
            v0 = v0.isel(time_counter=0) if "time_counter" in v0.dims else v0
            tmask = np.isfinite(v0.squeeze().values).astype(float)
        lonc, latc = Fcorners_from_T(lon, lat)
    if tmask.ndim == 3:
        tmask = tmask[0]

    gT = xr.Dataset({"glamt": (("y", "x"), lon), "gphit": (("y", "x"), lat)})
    cosalpha, sinalpha = Fcompute_rotation_angles(gT)
    return dict(lon=lon, lat=lat, lonc=lonc, latc=latc,
                tmask=tmask, cosalpha=cosalpha, sinalpha=sinalpha)


def first_level_if_vertical(da):
    """Keep only the first model level if the field carries a vertical dim.

    (time, z, y, x) -> (time, y, x)   and   (z, y, x) -> (y, x);
    (time, y, x) and (y, x) are returned unchanged.

    Usage:
        >>> da = li.first_level_if_vertical(ds["t_air"])   # (t, z, y, x) -> (t, y, x)

    """
    if da.ndim == 4:
        return da.isel({da.dims[-3]: 0})
    if da.ndim == 3 and da.dims[-3] != "time_counter":
        return da.isel({da.dims[-3]: 0})
    return da


# =====================================================================
# MAP MACHINERY (2026 NOTEBOOKS)
# =====================================================================
def print_provenance(spec, expe1=None, expe2=None, n_maps=None, tt=None):
    """Print what a map series draws: data, variables, source files and
    frequencies, straight from the spec (+ the actual map dates from tt).

    Call it once per run, right after the spec/steps/tt are known.

    Usage
    -----
    >>> print_provenance(spec, expe1=expe, n_maps=len(steps), tt=tt)
    """
    ofr = spec["open"]
    sh  = spec["shaded"]
    what = sh["var"] if "var" in sh else " + ".join(sh["expr"])
    src  = ofr[sh["ds"]]

    head = spec.get("namo", "?")
    who  = f"{expe1} vs {expe2}" if (expe1 and expe2) else (expe1 or "?")
    print(f"--- {head} | {who} " + "-" * 40)

    taxis, t0, t1, hmod = spec["steps"]
    s = ofr[taxis]
    sub = f"every {hmod} h" if hmod else "all steps"
    n  = f" | {n_maps} maps" if n_maps else ""
    print(f"steps   : {taxis} = {s[0]} '{s[1]}' | {t0} -> {t1} | {sub}{n}")

    res = f" | resample {sh['resample']}" if sh.get("resample") else ""
    per = " | per-step" if sh.get("per_step") else ""
    print(f"shaded  : {sh['ds']} = {src[0]} '{src[1]}' | {what}{res}{per}")

    w = spec.get("wind")
    if w:
        ws = ofr[w["ds"]]
        print(f"wind    : {w['ds']} = {ws[0]} '{ws[1]}' | "
              f"{w['u']}, {w['v']} | {w.get('mode')}")

    ie = spec.get("ice_edges")
    if ie:
        print(f"ice edge: ice = {ofr['ice'][0]} '{ofr['ice'][1]}' | siconc | "
              f"sic_resample: {ie.get('sic_resample')} | + OSTIA 0.2")

    if tt is not None:
        t = pd.to_datetime(np.asarray(tt))
        print(f"map dates: {t[0]} -> {t[-1]}")

def audit_step_times(P, i):
    """Print the ACTUAL date used for every ingredient of the figure of
    step i, and flag calendar-day mismatches.

    Reads the real stamps the pipeline used (not the spec's intent), so
    it also catches index-alignment mistakes: e.g. a 'qnet'-style spec
    whose resampled shaded field was isel'd at the wrong days will show
    'shaded (actual)' on a different day than 'steps axis (intent)'.

    i is the position in the plotted series (from the 'selected:' print
    or 0..len(P['steps'])-1).

    Usage
    -----
    >>> P = prep_two_expes("qnet", "TABL06", "NABL06", ice_edges=None)
    >>> audit_step_times(P, 10)
    """
    spec = P["spec"]
    sh   = spec["shaded"]
    e1, e2 = P.get("expe1", "expe1"), P.get("expe2", "expe2")
    rows = []

    t = P["tt"][i] if P["tt"] is not None else P["steps_time"][i]
    rows.append(("figure date / shaded " + e1, t))
    rows.append(("steps axis (intent)", P["steps_time"][i]))
    if P["tt"] is None:                      # per-step recipe: actual read
        rows.append(("shaded " + e1 + " (per-step)",
                     P["dsets1"][sh["ds"]].time_counter.values[P["steps"][i]]))
        rows.append(("shaded " + e2 + " (per-step)",
                     P["dsets2"][sh["ds"]].time_counter.values[P["steps2"][i]]))
    elif P.get("tt2") is not None:           # needs the tt2 capture in prep
        rows.append(("shaded " + e2 + " (actual)", P["tt2"][i]))

    w = P["wind"]
    if w is not None:                        # wind: what isel() actually took
        rows.append(("wind " + e1 + " (actual)",
                     P["dsets1"][w["ds"]].time_counter.values[P["steps"][i]]))
        rows.append(("wind " + e2 + " (actual)",
                     P["dsets2"][w["ds"]].time_counter.values[P["steps2"][i]]))

    if P["sic1"] is not None:                # model edges: matched stamps
        rows.append(("siconc " + e1, P["sic1"].time_counter.values[i]))
        rows.append(("siconc " + e2, P["sic2"].time_counter.values[i]))

    if P["ost"] is not None:                 # OSTIA: nearest to figure date
        rows.append(("OSTIA edge (nearest)",
                     P["ost"].sel(time=t, method="nearest")["time"].values))

    ofr = spec["open"]
    print(f"--- audit step {i} " + "-" * 45)
    print("frequencies: shaded", ofr[sh["ds"]],
          "| resample:", sh.get("resample"),
          "| wind", ofr[w["ds"]] if w else None,
          "| siconc 1h ->", spec.get("ice_edges"))
    days = []
    for label, stamp in rows:
        s = pd.to_datetime(stamp)
        days.append(s.normalize())
        print(f"{label:30s} {s}   day {s.date()}")
    udays = sorted(set(days))
    if len(udays) == 1:
        print("OK: every ingredient is on", str(udays[0].date()))
    else:
        print("MISMATCH! several days involved:",
              [str(d.date()) for d in udays])

def recap_specs(specs, only=None):
    """Recap of a MAP_SPECS dict: one block per spec with the data
    sources, frequencies and region of each ingredient.

    specs : the MAP_SPECS dict (notebook side)
    only  : list of keys to print (default: all, in dict order)

    Usage
    -----
    >>> recap_specs(MAP_SPECS)
    >>> recap_specs(MAP_SPECS, only=["qnet", "t2m-1D"])
    """

    def region_label(extent):
        lon0, lon1, lat0, lat1 = extent
        if lon1 - lon0 >= 359:
            return f"full Arctic, {lat0}-{lat1}N"
        def fmt(lon):
            return f"{abs(lon):g}{'E' if lon >= 0 else 'W'}"
        return f"sector {fmt(lon0)}..{fmt(lon1)}, {lat0}-{lat1}N"

    for key, spec in specs.items():
        if only and key not in only:
            continue
        ofr = spec.get("open", {})
        sh  = spec.get("shaded", {})
        what = sh.get("var") or " + ".join(sh.get("expr", []))
        res  = f" | resample {sh['resample']}" if sh.get("resample") else ""
        per  = " | per-step" if sh.get("per_step") else ""
        src  = ofr.get(sh.get("ds"), ("?", "?"))

        print(f"=== {key} " + "=" * 50)
        print(f"expe   : {spec.get('expe')} (default) | "
              f"outputs: {spec.get('namo')}")
        st = spec.get("steps")
        if st:
            taxis, t0, t1, hmod = st
            s = ofr.get(taxis, ("?", "?"))
            sub = f"every {hmod} h" if hmod else "all steps"
            print(f"steps  : {taxis} = {s[0]} '{s[1]}' | {t0} -> {t1} | {sub}")
        print(f"shaded : {sh.get('ds')} = {src[0]} '{src[1]}' | "
              f"{what}{res}{per}")
        w = spec.get("wind")
        if w:
            ws = ofr.get(w.get("ds"), ("?", "?"))
            print(f"wind   : {w.get('ds')} = {ws[0]} '{ws[1]}' | "
                  f"{w.get('u')}, {w.get('v')} | {w.get('mode')}")
        ie = spec.get("ice_edges")
        if ie:
            print(f"edges  : ice = {ofr['ice'][0]} '{ofr['ice'][1]}' | siconc | "
                  f"sic_resample: {ie.get('sic_resample')} | + OSTIA 0.2")
        else:
            print("edges  : none")
        ext = spec.get("extent")
        if ext:
            print(f"region : {region_label(ext)} "
                  f"(clon {spec.get('clon')} | geolabels {spec.get('geolabels')})")

            
def series_steps(tall, t0, t1, hour_mod=None):
    """Indices of the DatetimeIndex `tall` inside [t0, t1], every `hour_mod` hours.

    Usage:
        >>> steps = li.series_steps(ds.time_counter.to_index(), t0, t1, hour_mod=6)
    """
    m = (tall >= t0) & (tall <= t1)
    if hour_mod:
        m &= (tall.hour % hour_mod == 0)
    return np.where(m)[0]


def prep_wind_allsteps(wspec, dsets, grid, steps, interpoT):
    """Wind at all steps, masked, shifted to T points if needed, rotated.

    Returns (u_s, v_s), arrays (nt, ny, nx) at `steps`.

    Usage:
        >>> u_s, v_s = li.prep_wind_allsteps(spec["wind"], dsets, grid, steps, interpoT)

    """
    tbl = dsets[wspec["ds"]][[wspec["u"], wspec["v"]]].isel(time_counter=steps).load()
    u = np.where(grid["tmask"] > 0, first_level_if_vertical(tbl[wspec["u"]]).values, np.nan)
    v = np.where(grid["tmask"] > 0, first_level_if_vertical(tbl[wspec["v"]]).values, np.nan)
    if interpoT:
        u = 0.5 * (u + np.roll(u, 1, axis=-1))
        v = 0.5 * (v + np.roll(v, 1, axis=-2))
    return Frotate_vectors(u, v, grid["cosalpha"], grid["sinalpha"])


def prep_shaded(sh, dsets, grid, steps, steps_time=None):
    """Shaded 2-D field(s) at `steps` -> (fields, tt); NaN on land.

    Recipes (MAP_SPECS['shaded']):
      var          : variable name
      expr         : (a, b) -> plot a + b               (e.g. qnet)
      resample     : '1D' -> daily mean of the hourly file first
      resample_center: True -> after a '1D' resample, relabel the means at
                     12:00 (the day center), the same convention as the
                     NEMO/XIOS 1d daily-mean files (values are unchanged)
      offset       : additive offset, e.g. -273.15      (K -> degC)
      nearest_day  : pick the nearest day of a daily file for each step
                     (`steps_time` = the map times of the hourly axis)

    Usage:
        >>> fields, tt = li.prep_shaded(spec["shaded"], dsets, grid, steps)

    """
    ds = dsets[sh["ds"]]

    if sh.get("nearest_day"):
        da0 = ds[sh["var"]]
        fields = []
        for t in steps_time:
            f = first_level_if_vertical(da0.sel(time_counter=t, method="nearest")).squeeze()
            fields.append(np.where(grid["tmask"] > 0, f.values, np.nan))
        return np.asarray(fields), np.asarray(steps_time)

    da = (ds[sh["expr"][0]] + ds[sh["expr"][1]]) if "expr" in sh else ds[sh["var"]]
    if sh.get("resample"):
        da = da.resample(time_counter=sh["resample"]).mean()
        if sh.get("resample_center"):   # '1D': stamp the means at 12:00,
            da = da.assign_coords(      # like the NEMO 1d daily files
                time_counter=da["time_counter"] + np.timedelta64(12, "h"))
    da = first_level_if_vertical(da.isel(time_counter=steps).load())
    fields = np.where(grid["tmask"] > 0, da.values, np.nan)
    if "offset" in sh:
        fields = fields + sh["offset"]
    return fields, da["time_counter"].values


def build_cmap(spec):
    """(cmap, norm) from a MAP_SPECS entry (keys: cmap, bad/under/over, norm).

    Usage:
        >>> cmap, norm = li.build_cmap(spec)
    """
    cmap = copy.copy(cm.get_cmap(spec["cmap"]))
    cmap.set_bad(spec.get("bad", "#727171"), 1.)
    for k in ("under", "over"):
        if spec.get(k):
            getattr(cmap, f"set_{k}")(spec[k])
    n = dict(spec["norm"])            # copy: never mutate the spec
    kind = n.pop("kind", "Normalize")
    return cmap, getattr(mcolors, kind)(**n)


def prep_model_edge(sic, maskfile):
    """Grid + mask for the model siconc 0.2 contour, EXACT old process:
    nav_lon/nav_lat[1:, 1:] + field masked by tmaskutil[1:, 1:].

    Usage:
        >>> edge_grid = li.prep_model_edge(sic, maskfile)
    """
    meshmask  = xr.open_dataset(maskfile)
    tmaskutil = meshmask["tmaskutil"][0, :, :].values
    da        = sic.isel(time_counter=0)
    lon_c = da.nav_lon.squeeze().values.astype(float)[1:, 1:]
    lat_c = da.nav_lat.squeeze().values.astype(float)[1:, 1:]
    print("model contour grid:", lon_c.shape,
          "lon", f"[{lon_c.min():.1f}, {lon_c.max():.1f}]",
          "lat", f"[{lat_c.min():.1f}, {lat_c.max():.1f}]")
    print("tmaskutil shape:", tmaskutil.shape, "grid shape:", lon_c.shape)
    return lon_c, lat_c, tmaskutil


def model_ice_edge(ax, sic_i, edge_grid, color="k", linestyle="-", linewidth=1):
    """0.2 siconc contour of one simulation (the model ice edge) on `ax`.

    edge_grid: (lon_c, lat_c, tmaskutil) from prep_model_edge(); sic_i:
    one timestep of the (already step-selected) siconc DataArray.

    Usage (from a notebook, `from libseaice import libseaice as li`):
        >>> li.model_ice_edge(ax, sic.isel(time_counter=i), edge_grid)
    """
    lon_c, lat_c, tmaskutil = edge_grid
    sicit = sic_i[1:, 1:].where(tmaskutil[1:, 1:] > 0).values
    ax.contour(lon_c, lat_c, sicit, levels=[0.2], colors=color,
               linewidths=linewidth, linestyles=linestyle,
               transform=ccrs.PlateCarree(), zorder=200)


def ostia_ice_edge(ax, ost, t, color="k", linestyle="--", linewidth=1.5):
    """0.2 OSTIA (ERA5) ice-edge contour on `ax`, nearest time to `t`.

    Usage:
        >>> li.ostia_ice_edge(ax, ost, t, color="tab:red", linewidth=0.8)
    """
    ost_t = ost.sel(time=t, method="nearest")
    ax.contour(ost_t["longitude"].values, ost_t["latitude"].values,
               ost_t["sea_ice_fraction"].squeeze().values,
               levels=[0.2], colors=color, linewidths=linewidth,
               linestyles=linestyle, transform=ccrs.PlateCarree(), zorder=200)


def add_ice_edges(ax, sic_i, edge_grid, ostiadata, t):
    """model siconc 0.2 (solid) + OSTIA 0.2 (dashed) contours on `ax`.

    Shortcut for model_ice_edge() + ostia_ice_edge() with the original
    default styles (model solid black, OSTIA dashed black). For custom
    line styles on multi-panel figures, call the two helpers directly.

    Usage:
        >>> li.add_ice_edges(ax, sic_i, edge_grid, ostia, t)
    """
    model_ice_edge(ax, sic_i, edge_grid)
    ostia_ice_edge(ax, ostiadata, t)


def add_edge_legend(ax, model_label="BLK model ice edge"):
    """Legend for the two ice-edge contours drawn by add_ice_edges().

    Solid line = `model_label` (model siconc 0.2), dashed = ERA5 ice edge.

    Usage:
        >>> li.add_edge_legend(ax, model_label=ICE_EDGE_LABELS[expe])
    """
    leg_h = [Line2D([0], [0], color="k", lw=1,   linestyle="-"),
             Line2D([0], [0], color="k", lw=1.5, linestyle="--")]
    ax.legend(leg_h, [model_label, "ERA5 ice edge"],
              loc="lower left", bbox_to_anchor=(0.01, 0.55),
              fontsize=9, frameon=True, facecolor="white", framealpha=0.8,
              edgecolor="none", handlelength=1.6, borderpad=0.5)


def draw_map(fig, ax, field, lon, lat, lonc, latc, time, cmap, norm,
             extent=[-180, -120, 66, 90], clon=-150,
             title_prefix='', geolabels=True,
             u=None, v=None,                      # wind on the T grid (lon, lat)
             vector_scale=350, vector_color='black', vector_alpha=0.4,
             regrid_shape=20, vector_label=None,  # e.g. 10 -> quiverkey "10 m/s"
             vector_cmap=None, vector_norm=None,  # optional: color by wind speed
             vector_width=0.001, vector_headwidth=5,
             cb_ticks=None, cb_label='sea-ice concentration', cb_extend='max'):
    """Draw one NorthPolarStereo sea-ice map into an existing (fig, ax).

    Everything plot_var_map draws - field on the cell corners, coastline
    feature, extent, optional wind vectors + quiverkey, gridlines, date
    stamp, geo labels and the inset colorbar - minus the figure creation
    and plt.show(). `ax` must already carry the projection, e.g.
    plt.subplots(..., subplot_kw={"projection": ccrs.NorthPolarStereo(
    central_longitude=clon)}). For the cartopy/quiver gotchas, see the
    Notes of plot_var_map.

    Returns (m, q, cb): the pcolormesh, the quiver (None without wind)
    and the colorbar.

    Usage (from a notebook, `from libseaice import libseaice as li`):
        >>> fig, axs = plt.subplots(1, 3, subplot_kw={"projection":
        ...     ccrs.NorthPolarStereo(central_longitude=clon)})
        >>> m, q, cb = li.draw_map(fig, axs[0], field, lon, lat, lonc, latc,
        ...                        t, cmap, norm, extent=extent, clon=clon)
    """
    data_crs = ccrs.PlateCarree()


    m = ax.pcolormesh(lonc, latc, field, transform=data_crs, cmap=cmap, norm=norm,
                      shading='flat', zorder=2)
    ax.add_feature(cfeature.GSHHSFeature(scale='intermediate', levels=[1], facecolor='#E6E6E6',
                                         linewidth=0.4, edgecolor='#696969'), zorder=5)
    ax.set_extent(extent, crs=data_crs)
    # --- wind vectors (on top of the ice) ---
    q = None
    if u is not None:
        u_fix, v_fix = Fprepare_vectors_for_quiver(lon, lat, u, v)
        kw = dict(transform=data_crs, regrid_shape=regrid_shape, scale=vector_scale,
                  zorder=100, alpha=vector_alpha,
                  width=vector_width, headwidth=vector_headwidth)
        if vector_cmap is not None:
            spd = np.hypot(u_fix, v_fix)
            q = ax.quiver(lon, lat, u_fix, v_fix, spd, cmap=vector_cmap, norm=vector_norm, **kw)
        else:
            q = ax.quiver(lon, lat, u_fix, v_fix, color=vector_color, **kw)

        if vector_label is not None:
            if vector_cmap is not None and vector_norm is not None:
                cmap_obj = plt.get_cmap(vector_cmap)
                key_color = cmap_obj(vector_norm(vector_label))
            else:
                key_color = vector_color

            label = f'{vector_label} m/s'
            # --- placement (axes coordinates) ---
            key_X, key_Y = 0.06, 0.05
            pad = 0.012
            arrow_w = vector_label / vector_scale
            text_w = 0.011 * len(label)
            box_h = 0.030

            box_x = key_X - arrow_w / 2 - 1.8 * pad   # extra room on the left
            box_y = key_Y - box_h / 2
            box_w = arrow_w + text_w + 2.8 * pad      # grows with the extra pad

            box = FancyBboxPatch((box_x, box_y), width=box_w, height=box_h,
                                 boxstyle="round,pad=0.004",
                                 transform=ax.transAxes,
                                 facecolor='none',           # transparent fill
                                 edgecolor='k',              # black outline
                                 linewidth=0.8,
                                 zorder=5000)                # behind arrow & text
            ax.add_patch(box)
            ax.quiverkey(q, X=key_X, Y=key_Y, U=vector_label,
                         label=label, labelpos='E',
                         coordinates='axes', color=key_color,
                         labelcolor='k', fontproperties={'size': 10},
                         zorder=6001)

    gl = ax.gridlines(draw_labels=True, linestyle='-', linewidth=0.5, color='#696969',
                      alpha=0.8, zorder=500)
    gl.xformatter, gl.yformatter = LONGITUDE_FORMATTER, LATITUDE_FORMATTER
    gl.ylocator = mticker.FixedLocator(np.arange(60, 91, 10))
    gl.xlocator = mticker.FixedLocator(np.arange(-180, 180, 30))
    gl.top_labels, gl.bottom_labels = False, True
    gl.left_labels, gl.right_labels = True, False
    gl.xlabel_style = gl.ylabel_style = {'color': '#696969', 'fontsize': 10}


    ax.set_title('')
    ax.spines['geo'].set_visible(False)

    date_str = pd.to_datetime(time).strftime('%Y-%m-%d %H:%M')
    ax.text(0.02, 0.98, f"{title_prefix}{date_str}", transform=ax.transAxes,
            ha='left', va='top', fontsize=14, fontweight='bold', zorder=1000,
            bbox=dict(facecolor='white', alpha=0.8, edgecolor='none', pad=3))

    if geolabels:
        geo_labels = [
            (0.800, 0.425, 'Banks'), (0.800, 0.400, 'island'),
            (0.780, 0.935, 'Ellesmere'), (0.810, 0.910, 'island'),
            (0.880, 0.995, 'Greenland'), (0.850, 0.200, 'Canada'),
            (0.290, 0.130, 'USA'), (0.014, 0.160, 'Russia'),
        ]
        for (x, y, label) in geo_labels:
            ax.text(x, y, label, transform=ax.transAxes,
                    fontsize=10, va='top', ha='left', color='k', alpha=0.6, zorder=6000)

    cax = inset_axes(ax, width="40%", height="3%", loc='lower right', borderpad=3.8)
    cax.set_zorder(1000)
    cb = fig.colorbar(m, cax=cax, orientation='horizontal', extend=cb_extend)
    if cb_ticks is None:
        cb_ticks = [0, 0.5, 0.7, 0.8, 0.9, 0.95, 1]
    cb.set_ticks(cb_ticks)
    cb.ax.tick_params(labelsize=9)
    cb.set_label(cb_label, fontsize=10)

    return m, q, cb



def plot_var_map(field, lon, lat, lonc, latc, time, cmap, norm,
                    extent=[-180, -120, 66, 90], clon=-150,
                    title_prefix='', pltshowit=0, geolabels=True,
                    u=None, v=None,                      # wind on the T grid (lon, lat)
                    vector_scale=350, vector_color='black', vector_alpha=0.4,
                    regrid_shape=20, vector_label=None,  # e.g. 10 -> quiverkey "10 m/s"
                    vector_cmap=None, vector_norm=None,# optional: color by wind speed
                    vector_width=0.001, vector_headwidth=5,#
                    cb_ticks=None, cb_label='sea-ice concentration',cb_extend='max'):
    """Sea-ice concentration map (NorthPolarStereo) + optional wind vectors.

    Thin wrapper around draw_map(): creates the (10, 9) figure with the
    projection, draws, adjusts the margins, shows. To place a map inside a
    multi-panel figure, call draw_map() directly.

    lon/lat: T points (ny, nx) for the quiver; lonc/latc: corners (ny+1, nx+1).
    Returns (fig, ax, m, q).

    Notes
    -----
    Quiver gotchas (cartopy):

    * ORDER: ax.set_extent(extent, crs=data_crs) is called before ax.quiver
      on purpose. With regrid_shape set, cartopy regrids the vectors onto a
      regular grid spanning `target_extent`, which defaults to the axes
      extent AT THE MOMENT quiver() is called
      (target_extent = self.get_extent(self.projection) in GeoAxes.quiver).
      If set_extent came after quiver, the default full-disk NorthPolarStereo
      extent would be used: regrid_shape points spread over the whole polar
      disk, so almost no arrows appear in the plotted sector.

    * regrid_shape: a single int N is the MINIMUM grid dimension; the other
      axis is scaled up by the target extent's aspect ratio
      (GeoAxes._regrid_shape_aspect). regrid_shape=None disables regridding
      and draws every input grid point (very dense on a global grid).

    * u/v are pre-processed with Fprepare_vectors_for_quiver() (cos(lat)
      correction + renormalization) before plotting: cartopy's quiver with
      transform=ccrs.PlateCarree() expects d(lon)/dt, d(lat)/dt, so raw
      eastward/northward components give wrong arrow directions near the
      poles.
      Ref: https://github.com/SciTools/cartopy/issues/1179

    Usage:
        >>> cmap, norm = li.build_cmap(spec)
        >>> fig, ax, m, q = li.plot_var_map(fields[i], grid["lon"], grid["lat"],
        ...     grid["lonc"], grid["latc"], tt[i], cmap, norm,
        ...     title_prefix=expe, u=u_s[i], v=v_s[i], vector_label=10)

    """


    fig, ax = plt.subplots(figsize=(10, 9), facecolor='white',
                           subplot_kw={"projection": ccrs.NorthPolarStereo(central_longitude=clon)})

    m, q, cb = draw_map(fig, ax, field, lon, lat, lonc, latc, time, cmap, norm,
                        extent=extent, clon=clon, title_prefix=title_prefix,
                        geolabels=geolabels, u=u, v=v,
                        vector_scale=vector_scale, vector_color=vector_color,
                        vector_alpha=vector_alpha, regrid_shape=regrid_shape,
                        vector_label=vector_label, vector_cmap=vector_cmap,
                        vector_norm=vector_norm, vector_width=vector_width,
                        vector_headwidth=vector_headwidth, cb_ticks=cb_ticks,
                        cb_label=cb_label, cb_extend=cb_extend)

    fig.subplots_adjust(left=0.1, right=0.97, bottom=0.07, top=0.97)

    if pltshowit:
        plt.show()

    return fig, ax, m, q



# =====================================================================
# LEGACY PLOTTING
# =====================================================================

def Fsetcmapnorm(var2plt,vmin=-1,vmax=1,cblev=[0]):
        """Colormap, norm and color levels for known variables.

    var2plt in {'siconc','windsp','qt_ice','taum','taum_ice','sivelo-t',
    'sidefo-t','pblh','res','tos'}: each gets its hard-coded cmap, norm
    (Normalize or PowerNorm) and default cblev, used when cblev has a single
    element. Any other variable falls back to Spectral + Normalize.
    Returns (cmap, norm, cblev).
        """
            
        # color map field 
        if var2plt=='siconc':
            if len(cblev)==1:
                cblev=[0,0.6,0.8,0.9,0.95,0.99]
            cmap = cmocean.cm.ice
            cmap.set_bad('k',0.0)
            cmap.set_under('k')
            cmap.set_over('w')
            norm = mcolors.PowerNorm(gamma=4.5,vmin=vmin, vmax=vmax)
            
        # color map field 
        elif var2plt=='windsp':
            if len(cblev)==1:
                cblev=[0,0.7,0.8,0.85,0.9,0.95,0.99]
            cmap = cm.Spectral_r
            cmap.set_bad('k',1.)
            cmap.set_under('k')
            cmap.set_over('w')
            norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
 
        elif var2plt=='qt_ice':
            if len(cblev)==1:
                cblev=[-200,-100,0]
            cmap = cmocean.cm.matter
            cmap.set_bad('k',1.)
            cmap.set_under('w')
            cmap.set_over('k')
            norm = mcolors.Normalize(vmin=vmin, vmax=vmax)

        # color map field 
        elif ((var2plt=='taum')|(var2plt=='taum_ice')):
            if len(cblev)==1:
                cblev=[0,0.7,0.8,0.85,0.9,0.95,0.99]
            cmap = cm.Spectral_r
            cmap.set_bad('k',1.)
            cmap.set_under('w')
            cmap.set_over('k')
            #norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
            norm = mcolors.PowerNorm(gamma=0.3,vmin=vmin, vmax=vmax)
            

        # color map field 
        elif var2plt=='sivelo-t':
            if len(cblev)==1:
                print(cblev)
                cblev=[0,0.1,0.2]
            print(cblev)
            #cmap = cm.RdYlGn_r
            cmap = cmocean.cm.thermal
            cmap.set_bad('k',1.)
            cmap.set_under('k')
            cmap.set_over('w')
            norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
            
        # color map field 
        elif var2plt=='sidefo-t':
            if len(cblev)==1:
                cblev=[0,0.001e-4,0.01e-4,0.025e-4,0.05e-4,0.1e-4,0.2e-4,0.3e-4]
            cmap = cmocean.cm.thermal
            cmap.set_bad('r',1.)
            cmap.set_under('k')
            cmap.set_over('w')
            norm = mcolors.PowerNorm(gamma=0.3,vmin=vmin, vmax=vmax)
            
        elif (var2plt=='pblh'):
            if len(cblev)==1:
                cblev=[0,0.7,0.8,0.85,0.9,0.95,0.99]
            cmap = cm.Spectral_r
            cmap.set_bad('k',1.)
            cmap.set_under('w')
            cmap.set_over('k')
            #norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
            norm = mcolors.PowerNorm(gamma=0.3,vmin=vmin, vmax=vmax)

        # color map field 
        elif var2plt=='res':
            if len(cblev)==1:
                print(cblev)
                cblev=[0,2,30]
            print(cblev)
            #cmap = cm.RdYlGn_r
            cmap = cm.viridis_r
            cmap = cmocean.cm.ice
            cmap.set_bad('k',0.)
            cmap.set_under('k')
            cmap.set_over('w')
            norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
            
        # color map field 
        elif var2plt=='tos':
            if len(cblev)==1:
                print(cblev)
                cblev=[0,2,30]
            print(cblev)
            #cmap = cm.RdYlGn_r
            cmap = cm.Spectral_r
            cmap.set_bad('k',0.)
            cmap.set_under('k')
            cmap.set_over('w')
            norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
            
        else :
            if len(cblev)==1:
                cblev=[0,0.7,0.8,0.85,0.9,0.95,0.99]
            cmap = cm.get_cmap('Spectral')
            cmap.set_bad('k',1.)
            cmap.set_under('k')
            cmap.set_over('w')
            norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
        return cmap, norm,cblev


def Fmake_cmap(colors, position=None, bit=False):
    """Make a custom colormap from a list of RGB tuples.
    
    Parameters:
    - colors (list): List of RGB tuples.
    - position (list): List of positions for colors.
    - bit (bool): Whether the RGB values are in 8-bit format (0-255).
    
    Returns:
    colormap: Custom colormap object.
    """
    
    import matplotlib as mpl
    import numpy as np
    bit_rgb = np.linspace(0,1,256)
    if position == None:
        position = np.linspace(0,1,len(colors))
    else:
        if len(position) != len(colors):
            sys.exit("position length must be the same as colors")
        elif position[0] != 0 or position[-1] != 1:
            sys.exit("position must start with 0 and end with 1")
    if bit:
        for i in range(len(colors)):
            colors[i] = (bit_rgb[colors[i][0]],
                         bit_rgb[colors[i][1]],
                         bit_rgb[colors[i][2]])
    cdict = {'red':[], 'green':[], 'blue':[]}
    for pos, color in zip(position, colors):
        cdict['red'].append((pos, color[0], color[0]))
        cdict['green'].append((pos, color[1], color[1]))
        cdict['blue'].append((pos, color[2], color[2]))

    cmap = mpl.colors.LinearSegmentedColormap('my_colormap',cdict,256)
    return cmap


def Fmake_SLXcolormap(reverse=False,whichco='MJO',r=0,g=0,b=0):
    """Define a custom colormap.
    
    Parameters:
    - reverse (bool): Whether to reverse the colormap.
    - whichco (str): Which colors to use ('MJO', 'NCL', 'NCL_NOWI').
    - r (int): Red component of a single color.
    - g (int): Green component of a single color.
    - b (int): Blue component of a single color.
    
    Returns:
    colormap: Custom colormap object.
    """

    ### colors to include in my custom colormap
    if whichco=='MJO':
        colors_NCLbipo=[(176,17,3,1),(255,56,8,1),(255,196,1,1),(255,255,255,1),(255,255,255,1),(13,176,255,1),(2,88,255,1),(0,10,174,1)]

    if whichco=='NCL':
        colors_NCLbipo=[(11,76,95),(0,97,128),(0,161,191),(0,191,224),(0,250,250),(102,252,252),(153,250,250),(255,255,255),(255,255,255),(252,224,0),(252,191,0),(252,128,0),(252,64,0),(252,33,0),(128,0,0),(0,0,0)]

    if whichco=='NCL_NOWI':
        colors_NCLbipo=[(11,76,95),(0,97,128),(0,161,191),(0,191,224),(0,250,250),(102,252,252),(153,250,250),(255,255,255),(252,224,0),(252,191,0),(252,128,0),(252,64,0),(252,33,0),(128,0,0),(0,0,0)]
        
    if whichco=='bluyello':
        colors_NCLbipo=[(11,76,95),(0,97,128),(0,161,191),(0,191,224),(0,250,250),(102,252,252),(153,250,250),(255,255,255),(252,224,0),(252,191,0),(252,128,0),(252,64,0),(252,33,0),(128,0,0),(0,0,0)]
        
    if whichco=='oneco':
        colors_NCLbipo=[(r,g,b),(0,0,0)]

    ### Call the function Fmake_cmap which returns my colormap
    # NOTE (known issue, left as-is): 'make_cmap' is not defined in this
    # module; the two calls below should use Fmake_cmap.
    my_cmap_NCLbipo = make_cmap(colors_NCLbipo[:], bit=True)
    my_cmap_NCLbipo_r = make_cmap(colors_NCLbipo[::-1], bit=True)
    
    if reverse==True:
        my_cmap_NCLbipo = my_cmap_NCLbipo_r

    return(my_cmap_NCLbipo)


def Fmycolormap(levbounds,cm_base='Spectral_r',cu='w',co='k',istart=0):
    """Generate a custom colormap based on given level bounds.
    
    Parameters:
    - levbounds (array): [min, max, incr] min, max, and increment of the colormap.
    - cm_base (str): Base colormap name.
    - cu (str): Color for under bounds.
    - co (str): Color for over bounds.
    - istart (int): Starting index for colormap generation.
    
    Returns:
    tuple: Tuple containing the colormap and normalization objects.
    """
    lmin = levbounds[0]
    lmax = levbounds[1]
    incr = levbounds[2]
    levels = np.arange(lmin,lmax,incr)
    if ( (cm_base=='NCL') | (cm_base=='MJO') | (cm_base=='NCL_NOWI') ):
        # NOTE (known issue, left as-is): 'slx' is not defined in this
        # module; the call should use Fmake_SLXcolormap.
        nice_cmap = slx.make_SLXcolormap(whichco=cm_base)
    else:
        nice_cmap = plt.get_cmap(cm_base)
    colors = nice_cmap(np.linspace(istart/len(levels),1,len(levels)))[:]
    cmap, norm = from_levels_and_colors(levels, colors, extend='max')
    cmap.set_under(cu)
    cmap.set_over(co)
    return cmap,norm


def Fplot4panels(d1,d2,d3,d4,var2plt,it,pltshow=True,logo=True,pltsave=True,diro='./',ty='T',varty=1,maskoce=False,cmapforced="no",alphalogo=0.3,dpifig=300,cbar=True,sicol='no',sicolwdth=1,cblev=[0],pltzoom=False,x1=0,x2=0,x3=0,x4=0,rectcol='r',vmax=0.02,vmin=0,Lzoom=False,zoom=[0,0,0,0],textco='k',pltzone=False,distmask=0,threshmask=0.15):
        """
        Plot 4-panel figures with 4 maps.
    
        Parameters:
        ----------
        d1, d2, d3, d4: xarray.Dataset
            Datasets containing the data (experiments) to plot.
        var2plt : str
            Variable to plot.
        it : int
            Time index at which the maps should be plotted
        pltshow : bool, optional
            Whether to display the plot. Default is True.
        logo : bool, optional
            Whether to add a Datlas logo. Default is True.
        alphalogo : float, optional
            Alpha value for the logo. Default is 0.3.
        pltsave : bool, optional
            Whether to save the plot. Default is True.
        diro : str, optional
            Directory to save the plot. Default is './'.
        dpifig : int, optional
            Resolution (dpi) of the saved plot. Default is 300.
        ty : str, optional
            Type of data grid ('T', 'U', 'V', 'F'). Default is 'T'.
        varty : int, optional
            Variable type (1: ice, 2: ocean, 3: ABL). Default is 1.
        maskoce : bool, optional
            Whether to mask ocean data. Default is False.
    
        Lzoom : bool, optional
            Whether to use predefined zoom settings instead of full area. Default is False.
        zoom : list, optional
            Zoom coordinates [x_min, x_max, y_min, y_max]. Default is [0, 0, 0, 0].
            
        cbar : bool, optional
            Whether to add a colorbar. Default is True.
        cblev : list, optional
            Colorbar levels. Default is [0].
        vmax : float, optional
            Maximum value for the color scale. Default is 0.02.
        vmin : float, optional
            Minimum value for the color scale. Default is 0.
    
        sicol : str, optional
            Color for sea ice contours. Default is 'r'.
        sicolwdth : int, optional
            Line width for sea ice contours. Default is 1.
            
        pltzoom : bool, optional
            Whether to plot a rectangle on map to represent a rectangular area. Default is False.
        x1, x2, x3, x4 : int, optional
            Coordinates for rectangle area. Defaults are 0.
        rectcol : str, optional
            Color for zoom rectangle. Default is 'r'.
            
        pltzone : bool, optional
            Whether to plot line to represent a specific area on the map. Default is False.
        distmask : int, optional
            Distance mask value. Default is 0.
    
        textco : str, optional
            Color for text annotations. Default is 'k'.
    
        Returns:
        -------
        fig1 : matplotlib.figure.Figure
            The figure object.
        ax : numpy.ndarray
            Array of axis objects.
        cs : list
            List of contour plot objects.
        cs2 : list
            List of sea ice contour plot objects.
        cb : list
            List of colorbar objects.
    
        Examples:
        --------
        * 4 panels over full arctic, and dotted line for the dist2coast subregion:
        >>> allexps = li.Fload_experiments(experiments, diribase)
        >>> fig1,ax = li.Fplot4panels(allexps['ABLEVP903'],allexps['BLKEVP903'],allexps['ABLBBM903'],allexps['BLKBBM903'],'windsp',it,pltshow=True,diro=diro+"maps/",pltsave=False,varty=2,sicol='r',vmin=vmin,vmax=vmax,cblev=cblev,dpifig=600,pltzone=True,distmask=distmask,Lzoom=False,zoom=rect1,textco='k')
        * 4 panels over a sub-regions centered on the dist2coast area:
"""
        
        indices = [(0, 0), (1, 0), (0, 1), (1, 1)]
    
        # get mask
        if ty=='U':
            mask = d1.meshmask.umask[0,0,:,:]
        elif ty=='V':
            mask = d1.meshmask.vmask[0,0,:,:]
        elif ty=='F':
            mask = d1.meshmask.fmask[0,0,:,:]
        else:
            mask = d1.meshmask.tmask[0,0,:,:]
            
        # Get ice contour from sea ice concentration
        varsice = 'siconc'
        datasets = [d1, d2, d3, d4]
        icedat = [ds.datice[varsice].isel(time_counter=it).where(mask != 0) for ds in datasets]
        NT = d1.datice.time_counter.size
        tdate = d1.datice.time_counter.to_index()[it]
    
    
        # Mask ocean if required
        if maskoce:
            masks = [ds.datice['siconc'].isel(time_counter=it).where(mask != 0) for ds in datasets]

        # Get data to plot based on varty
        if varty == 1:
            data2plot = [ds.datice[var2plt].isel(time_counter=it).where(mask != 0) for ds in datasets]
            tlabel = d1.datice[var2plt].long_name + " (" + d1.datice[var2plt].units + ")"
        elif varty == 2:
            data2plot = [ds.datoce[var2plt].isel(time_counter=it).where(mask != 0) for ds in datasets]
            tlabel = d1.datoce[var2plt].long_name + " (" + d1.datoce[var2plt].units + ")"
        elif varty == 3:
            data2plot = [ds.databl[var2plt].isel(time_counter=it).where(mask != 0) for ds in datasets]
            tlabel = d1.databl[var2plt].long_name + " (" + d1.databl[var2plt].units + ")"

        # Apply mask if required
        if maskoce:
            data2plot = [data.where(mask > 0.15) for data, mask in zip(data2plot, masks)]
        
        if Lzoom:
            gridinc=50
            # name of plot to output
            namo="4panZOOM_"+d1.prefix+d1.freq+"_"+var2plt+"_"+str(it).zfill(4)    
        else:
            gridinc=100
            # name of plot to output
            namo="4pan_"+d1.prefix+d1.freq+"_"+var2plt+"_"+str(it).zfill(4)    


        # plot title
        titles = [
            d1.frc[0:3] + "+" + d1.rheol,
            d2.frc[0:3] + "+" + d2.rheol,
            d3.frc[0:3] + "+" + d3.rheol,
            d4.frc[0:3] + "+" + d4.rheol
            ]
        
        cmap,norm,cblev = Fsetcmapnorm(var2plt,vmin=vmin,vmax=vmax,cblev=cblev)
        if (cmapforced != "no"):
            cmap = copy.copy(cm.get_cmap(cmapforced))

        # Main plot
        fig1, ax = plt.subplots(2, 2, figsize=[12, 12], facecolor='w', gridspec_kw={'width_ratios': [1, 1]})

        for (i, j), data, ice in zip(indices, data2plot, icedat):
                cs, ax[i, j] = FplotmapSI_gp(fig1, ax[i, j], data, cmap, norm, plto='tmp_plot', gridpts=True, gridptsgrid=True, gridinc=gridinc, gstyle='darkstyle')
                if sicol != "no":
                    cs_ice = ax[i, j].contour(ice, alpha=0.9, colors=sicol, linestyles="-", linewidths=sicolwdth, levels=np.arange(threshmask,threshmask+0.01,threshmask)) 
                else:
                    cs2 = None
                    
        if Lzoom:
            #--- set axes for each subplot
            for i in range(2):
                for j in range(2):
                    ax[i,j].set_xlim([zoom[0],zoom[1]])
                    ax[i,j].set_ylim([zoom[2],zoom[3]])
                    
            #--- display date
            tcolordate=textco 
            tsizedate=10
            for i in range(2):
                for j in range(2):
                    ax[i,j].annotate(tdate,xy=(250,530),xycoords='data', color=tcolordate,size=tsizedate)
                    
            #--- display title
            ticol=textco
            tisi=12
            for (i, j), title in zip(indices, titles):
                ax[i, j].annotate(title, xy=(120,530), xycoords='data', color=ticol, size=tisi)
        else: # if all arctic
             #--- display date
            tcolordate="#dfdfdf"
            tsizedate=10
            for i in range(2):
                for j in range(2):
                    ax[i,j].annotate(tdate,xy=(20,520),xycoords='data', color=tcolordate,size=tsizedate)
            #--- display title
            ticol='w'
            tisi=12
            for (i, j), title in zip(indices, titles):
                ax[i, j].annotate(title, xy=(380, 543), xycoords='data', color=ticol, size=tisi)

        # add colorbar
        if cbar:
            if Lzoom:
                barco='k'
            else:
                barco=textco
                
            cb3 = Fpltcolorbar(fig1,ax[0,1],var2plt,norm,cmap,cblev,tlabel,F4P=True,textco=barco)
            cb4 = Fpltcolorbar(fig1,ax[1,1],var2plt,norm,cmap,cblev,tlabel,F4P=True,textco=barco)
           
    
    
        # add Datlas logo
        if logo:
            FaddDatlasLogo(fig1,alpha=alphalogo,NbP=4)

        # Whether to plot a rectangle on map to represent a rectangular area. Default is False.
        if pltzoom:
            for i in range(2):
                for j in range(2):
                    rect = patches.Rectangle((x1, x2), x3, x4, linewidth=1, edgecolor=rectcol, facecolor='none', zorder=20)
                    ax[i, j].add_patch(rect)

        # Whether to plot line to represent a specific area on the map. Default is False.
        if pltzone:
            for i in range(2):
                for j in range(2):
                    cssel   = ax[i,j].contour(distmask.tmask,alpha=0.7,colors='k',linestyles="--",linewidths=1.5,levels=np.arange(1.,2,1.5))
        
    
        plt.subplots_adjust(
                    wspace=0.1, 
                    hspace=0.1)
        
        if pltshow:
            plt.show()

        if pltsave:    
        # Save fig in png, resolution dpi    
            Fsaveplt(fig1,diro,namo,dpifig=dpifig)
            plt.close(fig1)
            
        return fig1,ax


def Fplot3panels(d1, d2, var2plt, it, compdiff=False, pltshow=True, logo=True, pltsave=True, diro='./', 
                 ty='T', varty=1, maskoce=False, alphalogo=0.3, dpifig=300, cbar=True, sicol='r', 
                 sicolwdth=1, cblev=[0], cblev2=[0], pltzoom=False, x1=0, x2=0, x3=0, x4=0, 
                 rectcol='r', vmax=0.02, vmin=0, vmax2=0.02, vmin2=0, cmapforced="no", 
                 cmapforced2="no", Lzoom=False, zoom=[0, 0, 0, 0], textco='k', pltzone=False, 
                 distmask=0, suffix=""):
    """
    Plot 3-panel figures with 3 maps: d1, d2, and the difference between d1 and d2.
    """

    # Get the mask based on the type
    if ty == 'U':
        mask = d1.meshmask.umask[0, 0, :, :]
    elif ty == 'V':
        mask = d1.meshmask.vmask[0, 0, :, :]
    elif ty == 'F':
        mask = d1.meshmask.fmask[0, 0, :, :]
    else:
        mask = d1.meshmask.tmask[0, 0, :, :]

    # Get ice contour from sea ice concentration
    varsice = 'siconc'
    datasets = [d1, d2]
    icedat = [ds.datice[varsice].isel(time_counter=it).where(mask != 0) for ds in datasets]
    tdate = d1.datice.time_counter.to_index()[it].strftime('%Y-%m-%d %H:%M')
    #tdate  = predate.strftime('%Y-%m-%d %H:%M')
    comptime = compute_days_since_initialtime(d1, it)[1]

    # Mask ocean if required
    if maskoce:
        masks = [ds.datice['siconc'].isel(time_counter=it).where(mask != 0) for ds in datasets]

    # Get data to plot based on varty
    if varty == 1:
        data2plot = [ds.datice[var2plt].isel(time_counter=it).where(mask != 0) for ds in datasets]
        tlabel = d1.datice[var2plt].long_name + " (" + d1.datice[var2plt].units + ")"
    elif varty == 2:
        data2plot = [ds.datoce[var2plt].isel(time_counter=it).where(mask != 0) for ds in datasets]
        tlabel = d1.datoce[var2plt].long_name + " (" + d1.datoce[var2plt].units + ")"
    elif varty == 3:
        data2plot = [ds.databl[var2plt].isel(time_counter=it).where(mask != 0) for ds in datasets]
        tlabel = d1.databl[var2plt].long_name + " (" + d1.databl[var2plt].units + ")"

    # Apply mask if required
    if maskoce:
        data2plot = [data.where(mask > 0.15) for data, mask in zip(data2plot, masks)]

    # Compute the difference if required
    data_difference = data2plot[1] - data2plot[0] if compdiff else None

    # Set grid increment and plot name based on zoom
    gridinc = 50 if Lzoom else 100
    if compdiff:
        suffix=suffix+"_DIFF"
    namo = "3panZOOM_" + d1.prefix + d1.freq + "_" + var2plt+ "_" + suffix  + "_" + str(it).zfill(4) if Lzoom else \
           "3pan_" + d1.prefix + d1.freq + "_" + var2plt + "_" + suffix + "_" + str(it).zfill(4)

    # Plot titles
    titles = [
        d1.frc[0:4] + "+" + d1.rheol,
        d2.frc[0:4] + "+" + d2.rheol,
        "Difference"
    ]

    # Set colormap and normalization for d1 and d2
    cmap, norm, cblev = Fsetcmapnorm(var2plt, vmin=vmin, vmax=vmax, cblev=cblev)
    
    if (cmapforced != "no"):
        cmap = copy.copy(cm.get_cmap(cmapforced))

    # Set colormap and normalization for the difference
    cmap_diff, norm_diff, cblev_diff = Fsetcmapnorm(var2plt, vmin=vmin2, vmax=vmax2, cblev=cblev2)
    if (cmapforced2 != "no"):
        cmap_diff = copy.copy(cm.get_cmap(cmapforced2))
        cmap_diff.set_under('cyan')
        cmap_diff.set_over('orange')
        norm_diff = mcolors.Normalize(vmin=vmin2, vmax=vmax2)
 
    # Main plot
    fig1, ax = plt.subplots(1, 3, figsize=[18, 4], facecolor='w', gridspec_kw={'width_ratios': [1, 1, 1]})

    # Plot the data
    for i, (a, data, ice) in enumerate(zip(ax, data2plot + [data_difference], icedat + [None])):
        if i < 2:  # For d1 and d2
            cs, a = FplotmapSI_gp(fig1, a, data, cmap, norm, plto='tmp_plot', gridpts=True, 
                                     gridptsgrid=True, gridinc=gridinc, gstyle='darkstyle')
            cs_ice = a.contour(ice, alpha=0.9, colors=sicol, linestyles="-", linewidths=sicolwdth,
                               levels=np.arange(0.15, 0.16, 0.15))
            #a.set_title(titles[i])
        else:  # For the difference
            cs_diff, a = FplotmapSI_gp(fig1, a, data, cmap_diff, norm_diff, plto='tmp_plot', 
                                           gridpts=True, gridptsgrid=True, gridinc=gridinc, 
                                           gstyle='darkstyle')
            #a.set_title(titles[i])
            if ice is not None:
                cs_ice_diff = a.contour(ice, alpha=0.9, colors=sicol, linestyles="-", linewidths=sicolwdth,
                                        levels=np.arange(0.15, 0.16, 0.15))

    # Zoom settings and annotations
    if Lzoom:
        for a in ax:
            a.set_xlim([zoom[0], zoom[1]])
            a.set_ylim([zoom[2], zoom[3]])
            a.annotate(tdate, xy=(105, 510), xycoords='data', color="#dfdfdf", size=10)
            a.annotate("T0 + "+str(comptime)+" days", xy=(105, 500), xycoords='data', color="#dfdfdf", size=10)
            a.annotate(titles[ax.tolist().index(a)], xy=(250, 530), xycoords='data', color="#dfdfdf", size=12)
    else:
        for a in ax:
            a.annotate(tdate, xy=(10, 520), xycoords='data', color="#dfdfdf", size=10)
            a.annotate("T0 + "+str(comptime)+" days", xy=(10, 490), xycoords='data', color="#dfdfdf", size=10)
            a.annotate(titles[ax.tolist().index(a)], xy=(380, 520), xycoords='data', color='w', size=12)

    # Add colorbars
    if cbar:
        barco = 'k' if Lzoom else textco
        cb1 = Fpltcolorbar(fig1, ax[0], var2plt, norm, cmap, cblev, tlabel, F4P=True, textco=barco)
        cb2 = Fpltcolorbar(fig1, ax[1], var2plt, norm, cmap, cblev, tlabel, F4P=True, textco=barco)
        cb_diff = Fpltcolorbar(fig1, ax[2], var2plt, norm_diff, cmap_diff, cblev_diff, tlabel, 
                                   F4P=True, textco=barco,extend="both")

    
    # Add logo
    if logo:
        FaddDatlasLogo(fig1, alpha=alphalogo, NbP=4)

    # Plot rectangle if required
    if pltzoom:
        for a in ax:
            rect = patches.Rectangle((x1, x2), x3, x4, linewidth=1, edgecolor=rectcol, facecolor='none', zorder=20)
            a.add_patch(rect)

    # Plot zone contour if required
    if pltzone:
        for a in ax:
            a.contour(distmask.tmask, alpha=0.7, colors='k', linestyles="--", linewidths=1.5, levels=np.arange(1., 2, 1.5))

    # Adjust subplot spacing
    fig1.subplots_adjust(left=0.05, right=0.95, top=0.95, bottom=0.05, wspace=0.4)

    # Show and/or save the figure
    if pltshow:
        plt.show()
    if pltsave:
        Fsaveplt(fig1, diro, namo, dpifig=dpifig)
        plt.close(fig1)

    # Return the figure and axes
    return fig1, ax  # Ensure this line is present


def Fplotrst(datrst,nbb,var2plt,meshmask,it,avecat=False,inum=0,ratio=True,var2pltref=0,pltshow=True,logo=True,pltsave=True,diro='./',ty='T',varty=1,alphalogo=0.3,dpifig=300,cbar=True,sicol='r',sicolwdth=2,pltzoom=False,x1=0,x2=0,x3=0,x4=0,rectcol='r',vmax=10,vmin=0,cblev=[0],linnorm=True,Lzoom=False,zoom=[0,0,0,0],textco='w',pltzone=False,distmask=0,suffix="",cmapforced="no"):
        """Plot map of sea ice restart file

        Parameters:
        - var2plt (str): Variable to plot.
        - it (int): Time index.
        - pltshow (bool): Whether to display the plot.
        - logo (bool): Whether to add Datlas logo.
        - pltsave (bool): Whether to save the plot.
        - varty (int): Variable type (1: ice, 2: ocean, 3: ABL).
        - alphalogo (float): Alpha value for logo.
        - dpifig (int): Resolution (dpi) of the saved plot.
        - cbar (bool): Whether to add a colorbar.
        - sicol (str): Color for sea ice contours.
        - pltzoom (bool): Whether to zoom the plot.
        - x1, x2, x3, x4 (int): Coordinates for zoomed area.
        - rectcol (str): Color for zoom rectangle.

        Returns:
        - fig1: Figure object.
        - ax: Axis object.
        - cs: Contour plot object.
        - cb: Colorbar object.
        """
        
        # get mask
        mask = meshmask.tmask[0,0,:,:]
            
        # get time size
        NT=datrst.time_counter.size
        # date
        tdate=datrst.time_counter.to_index()[it]
    
        
        # get data to plot 

        if 'numcat' in datrst[var2plt].dims:
            if avecat:
                data2plot = datrst[var2plt].isel(time_counter=it).sum(dim='numcat').where(mask!=0)
            else:
                data2plot = datrst[var2plt].isel(time_counter=it,numcat=inum).where(mask!=0)
            
        else:
            data2plot = datrst[var2plt].isel(time_counter=it).where(mask!=0)
            # text label near colorbar
        
        tlabel=var2plt
        

        # plot title
        mb = datrst.attrs.get('mb')
        corrlen = datrst.attrs.get('corrlen')
        std = datrst.attrs.get('std')
        if mb==0:
             titleplt="RST unperturbed"
        else:
            titleplt="RST_mb"+str(mb).zfill(3)+" (l"+str(corrlen)+" std"+str(std)+")"
        print(titleplt)

        if (cmapforced != "no"):
            extend="both"
        else:
            extend="no"
    
        # NOTE (known issue, left as-is): Fsetcmapnorm has no 'linnorm' parameter.
        cmap,norm,cblev = Fsetcmapnorm(var2plt,vmin=vmin,vmax=vmax,cblev=cblev,linnorm=linnorm)

        if (cmapforced != "no"):
            cmap = copy.copy(cm.get_cmap(cmapforced))
            cmap.set_under('cyan')
            cmap.set_over('orange')
            

        # main plot
        fig1,(ax) = plt.subplots(1, 1, figsize=[9, 9],facecolor='w')

        if Lzoom:
            gridinc=20   
            # name of plot to output
            namo="ZOOM_"+var2plt+"_RST_mb"+str(mb).zfill(3)+"_l"+str(corrlen)+"_std"+str(std)+"_"+str(it).zfill(4)+"-"+suffix   
        else:
            gridinc=100
            # name of plot to output
            namo="RST_"+var2plt+"_mb"+str(mb).zfill(3)+"_l"+str(corrlen)+"_std"+str(std)+"_"+str(it).zfill(4)+"-"+suffix
        
            
        cs,ax = FplotmapSI_gp(fig1,ax,data2plot,cmap,norm,plto='tmp_plot',gridpts=True,gridptsgrid=True,gridinc=gridinc,gstyle='darkstyle')

        if Lzoom:    
            plt.xlim(zoom[0],zoom[1])
            plt.ylim(zoom[2],zoom[3])
            
            # add date on plot
            tcolordate=textco #"#848484"
            tsizedate=14
            ax.annotate(tdate,xy=(110,502),xycoords='data', color=tcolordate,size=tsizedate)

            # add title exp
            ax.annotate(titleplt,xy=(110,530),xycoords='data', color=tcolordate,size=tsizedate*1.3) 
            
            if pltzone:
                cs3   = ax.contour(distmask.tmask,alpha=0.7,colors='k',linestyles="--",linewidths=1.5,levels=np.arange(1.,2,1.5))
        else:
            # add date on plot
            tcolordate=textco #"#848484"
            tsizedate=14
            ax.annotate(tdate,xy=(15,550),xycoords='data', color=tcolordate,size=tsizedate)

            # add title exp
            ax.annotate(titleplt,xy=(15,520),xycoords='data', color=tcolordate,size=tsizedate*1.3)         

            # add Datlas logo
            if logo:
                FaddDatlasLogo(fig1,alpha=alphalogo)

            if pltzoom:
                rect = patches.Rectangle((x1, x2), x3, x4, linewidth=1, edgecolor=rectcol, facecolor='none',zorder=20)
                ax.add_patch(rect)
                
            if pltzone:
                cs3   = ax.contour(distmask.tmask,alpha=0.7,colors='k',linestyles="--",linewidths=1.5,levels=np.arange(1.,2,1.5))
        
        
        # add colorbar
        if cbar:
            cb = Fpltcolorbar(fig1,ax,var2plt,norm,cmap,cblev,tlabel,textco=textco,F4P=False,extend=extend)   

        if pltshow:
            plt.show()

        if pltsave:    
        # Save fig in png, resolution dpi    
            Fsaveplt(fig1,diro,namo,dpifig=dpifig)
            plt.close(fig1)
            
        return fig1,ax,cs,cb


def FplotmapSI_gp(fig3,ax,data2plot,cmap,norm,plto='tmp_plot',gridpts=True,gridptsgrid=False,gridinc=200,gstyle='lightstyle'): 
    """Plot sea ice map on a geographical projection.
    
    Parameters:
    - fig3: Figure properties.
    - ax: Axis properties.
    - data2plot: Data to plot (xarray).
    - cmap: Colormap for the plot.
    - norm: Normalization for the colormap.
    - plto (str): output plot name.
    - gridpts (bool): Whether to show grid points on axes.
    - gridptsgrid (bool): Whether to show grid points with a grid.
    - gridinc (int): Grid increment.
    - gstyle (str): Grid style ('lightstyle', 'darkstyle', 'ddarkstyle').
    
    Returns:
    tuple: Tuple containing the plot object and the axis object.
    """
    
    cs  = ax.pcolormesh(data2plot,cmap=cmap,norm=norm)

    #ax = plt.gca()
    # Remove the plot frame lines. 
    ax.spines["top"].set_visible(False)  
    ax.spines["bottom"].set_visible(False)  
    ax.spines["right"].set_visible(False)  
    ax.spines["left"].set_visible(False)  

    ax.tick_params(axis="both", which="both", bottom="off", top="off",  
                labelbottom="off", labeltop='off',left="off", right="off", labelright="off",labelleft="off")  

    
    #if gridpts:
    # show gridpoint on axes
    #    ax.tick_params(axis="both", which="both", bottom="off", top="off",  
    #            labelbottom="off", labeltop='off',left="off", right="off", labelright="off",labelleft="off")  
    #    plto = plto+"_wthgdpts"

    if gridptsgrid:
        lstylegrid=(0, (5, 5)) 
        if (gstyle=='darkstyle'):
            cmap.set_bad('#424242')
            lcolorgrid='w'#"#585858" # "#D8D8D8"
            tcolorgrid='#848484'#"#848484"
            
        if (gstyle=='ddarkstyle'):
            cmap.set_bad('#424242')
            lcolorgrid='w'#"#585858" # "#D8D8D8"
            tcolorgrid='w'#'#848484'#"#848484"
        if (gstyle=='lightstyle'):
            cmap.set_bad('w')
            lcolorgrid="#585858" # "#D8D8D8"
            tcolorgrid='#848484'#"#848484"            

        lalpha=0.2
        lwidthgrid=1.
        #ax = plt.gca()
        ax.xaxis.set_major_locator(mticker.MultipleLocator(gridinc))
        ax.yaxis.set_major_locator(mticker.MultipleLocator(gridinc))   
        ax.tick_params(colors=tcolorgrid,which="both", bottom=True, top=False,  
                labelbottom=True, labeltop=False,left=True, right=False, labelright=False,labelleft=True)
        ax.grid(which='major',linestyle=lstylegrid,color=lcolorgrid,alpha=lalpha,linewidth=lwidthgrid)
        ax.axhline(y=1.,xmin=0, xmax=883,zorder=10,color=lcolorgrid,linewidth=lwidthgrid,linestyle=lstylegrid,alpha=lalpha )
    
    return cs,ax


def FplotmapARCTIC_gp(fig3,ax,data2plot,cmap,norm,plto='tmp_plot',gridpts=True,gridptsgrid=False,gridinc=200,gstyle='lightstyle'): 
    """Plot Arctic sea ice map on a geographical projection.
    
    Parameters:
    - fig3: Figure properties.
    - ax: Axis properties.
    - data2plot: Data to plot.
    - cmap: Colormap for the plot.
    - norm: Normalization for the colormap.
    - plto (str): Plot name.
    - gridpts (bool): Whether to show grid points on axes.
    - gridptsgrid (bool): Whether to show grid points with a grid.
    - gridinc (int): Grid increment.
    - gstyle (str): Grid style ('lightstyle', 'darkstyle', 'ddarkstyle').
    
    Returns:
    tuple: Tuple containing the plot object and the axis object.
    """
    
    cs  = ax.pcolormesh(data2plot,cmap=cmap,norm=norm)

    #ax = plt.gca()
    # Remove the plot frame lines. 
    ax.spines["top"].set_visible(False)  
    ax.spines["bottom"].set_visible(False)  
    ax.spines["right"].set_visible(False)  
    ax.spines["left"].set_visible(False)  

    ax.tick_params(axis="both", which="both", bottom="off", top="off",  
                labelbottom="off", labeltop='off',left="off", right="off", labelright="off",labelleft="off")  

    
    if gridpts:
    # show gridpoint on axes
        ax.tick_params(axis="both", which="both", bottom="off", top="off",  
                labelbottom="on", labeltop='off',left="off", right="off", labelright="off",labelleft="on")  
        plto = plto+"_wthgdpts"

    if gridptsgrid:
        lstylegrid=(0, (5, 5)) 
        if (gstyle=='darkstyle'):
            cmap.set_bad('#424242')
            lcolorgrid='w'#"#585858" # "#D8D8D8"
            tcolorgrid='#848484'#"#848484"
            
        if (gstyle=='ddarkstyle'):
            cmap.set_bad('#424242')
            lcolorgrid='w'#"#585858" # "#D8D8D8"
            tcolorgrid='w'#'#848484'#"#848484"
        if (gstyle=='lightstyle'):
            cmap.set_bad('w')
            lcolorgrid="#585858" # "#D8D8D8"
            tcolorgrid='#848484'#"#848484"            

        lalpha=0.2
        lwidthgrid=1.
        #ax = plt.gca()
        ax.xaxis.set_major_locator(mticker.MultipleLocator(gridinc))
        ax.yaxis.set_major_locator(mticker.MultipleLocator(gridinc))   
        ax.tick_params(axis='x', colors=tcolorgrid)
        ax.tick_params(axis='y', colors=tcolorgrid)
        ax.grid(which='major',linestyle=lstylegrid,color=lcolorgrid,alpha=lalpha,linewidth=lwidthgrid)
        ax.axhline(y=1.,xmin=0, xmax=883,zorder=10,color=lcolorgrid,linewidth=lwidthgrid,linestyle=lstylegrid,alpha=lalpha )
    
    return cs,ax


def Fpltcolorbar(fig1,ax,var2plt,norm,cmap,cblev,tlabel,textco='w',F4P=False,F2P=False,extend="no"):
        """Colorbar attached inside one panel of a multi-panel figure.

    F4P=True -> vertical, to the right of the 4-panel axes; otherwise
    horizontal, above the axes. `extend` is derived from var2plt unless
    given. Returns the colorbar.
        """

        if (extend =="no"):    # else defined in parameters
            if var2plt=='siconc':
                extend='neither'
            elif var2plt=='qt_ice':
                extend='both'
            else:
                extend='max'

        if (F4P==True):
            axins1 = inset_axes(ax,
                        height="70%",  # height : 5%
                        width="10%",
                        bbox_to_anchor=(0.89, -0.1,0.2,0.9),
                        bbox_transform=ax.transAxes,
                        borderpad=0)
            cb = fig1.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap),cax=axins1, orientation='vertical',ticks=cblev,label=tlabel,extend=extend)  
            sizlab=10
            sizti=10
            col=textco
            
        else:
            axins1 = inset_axes(ax,
                        height="10%",  # height : 5%
                        width="50%",
                        bbox_to_anchor=(0.08, 0.79,0.9,0.2),
                        bbox_transform=ax.transAxes,
                        borderpad=0)
            cb = fig1.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap),cax=axins1, orientation='horizontal',ticks=cblev,label=tlabel,extend=extend) 
            sizlab=14
            sizti=12
            col=textco
            
                
        # set colorbar label plus label color
        cb.set_label(label=tlabel,color=col,size=sizlab)

        # set colorbar tick color
        cb.ax.xaxis.set_tick_params(color=col,size=sizti)

        # set colorbar edgecolor 
        cb.outline.set_edgecolor(col)

        # set colorbar ticklabels
        plt.setp(plt.getp(cb.ax.axes, 'xticklabels'), color=col)

        return cb


def Faddcolorbar(fig,cs,ax,levbounds,levincr=1,tformat="%.2f",tlabel='',shrink=0.45,facmul=1.,orientation='vertical',tc='k',loc='lower right',wth="15%",bbta=(0.08, -0.1,0.9,0.2)):
    """Function to add a customized colorbar to a figure.
    
    Parameters:
    - fig: Figure properties.
    - cs: Plotted field properties.
    - ax: Axis properties.
    - levbounds (array): [min, max, incr] min, max, and increment of the requested colormap.
    - levincr (int): Increment at which to display colorbar labels.
    - tformat (str): Default is "%.2f".
    - tlabel (str): Label to display near the colorbar.
    - shrink (float): Proportion in [0,1] for the relative size of the colorbar compared to axis.
    - facmul (float): Multiplication factor for displaying colorbar labels in a different unit.
    - orientation (str): 'horizontal' or 'vertical'.
    - tc (str): Color of text labels and ticks.
    - loc (str): Position of the colorbar (default is 'lower right').
    - wth (str): Percentage setting the height of a horizontal colorbar.
    - bbta (tuple): Bounding box defining the location of the colorbar. Default is (0.08, -0.1,0.9,0.2).
    
    Returns:
    dict: Colorbar properties (cb).
    """
    
    lmin = levbounds[0]
    lmax = levbounds[1]
    incr = levbounds[2]
    levels = np.arange(lmin,lmax,incr)
    cblev = levels[::levincr]
    
    if orientation =='horizontal':
        axins1 = inset_axes(ax,
                        height=wth,  # height : 5%
                            width="50%",
                        bbox_to_anchor=bbta,
                        bbox_transform=ax.transAxes,
                        borderpad=0)

    if orientation =='vertical':
        axins1 = inset_axes(ax,
                        height="50%",  # height : 5%
                            width="2%",
                        loc='center left',
                       borderpad=2)

    cb = fig.colorbar(cs,cax=axins1,
                                    extend='both',                   
                                    ticks=cblev,
                                    spacing='uniform',
                                    orientation=orientation,
                                    )
    
    new_tickslabels = [tformat % i for i in cblev*facmul]
    cb.set_ticklabels(new_tickslabels)
    cb.ax.set_xticklabels(new_tickslabels, rotation=70,size=10,color=tc)
    cb.ax.tick_params(labelsize=10,color=tc) 
    cb.set_label(tlabel,size=14,color=tc)
    
    return cb


def FplotSP(freqs,spdat2plot,xmin,xmax,sp2=[0.],sp3= [0.],sp4=[0.],sp5=[0.],co='#DF3A01',co2='#0B4C5F',co3='#D0FA58',co4='k',co5='k',ti1='no',ti2='no',ti3='no',ti4='no',ti5='no',title='no'):
        """
        Plot time spectrum (up to 5 lines).
        """
        ax2 =  plt.gca() 

        l1 = plt.plot(freqs,spdat2plot,co,linewidth=2.0,label=ti1)
        print('ts1')
        if any(sp2)!=0:
            print('ts2')
            l2 = plt.plot(freqs,sp2,co2,linewidth=1.5,alpha=0.5,linestyle="--",label=ti2)
        if any(sp3)!=0:
            print('ts3')
            l3 = plt.plot(freqs,sp3,co3,linewidth=1.0,alpha=0.9,linestyle="-",label=ti3)  
        if any(sp4)!=0:
            print('ts4')
            l4 = plt.plot(freqs,sp4,co4,linewidth=0.8,alpha=0.7,linestyle=":",label=ti4)  
        if any(sp5)!=0:
            print('ts5')
            l5 = plt.plot(freqs,sp5,co5,linewidth=1,alpha=0.5,linestyle="-",label=ti5)  
            
        ax2.set_xscale('log', nonposx='clip')
        ax2.set_yscale('log', nonposy='clip')

        #---- X-Ticks 
        ax2.set_xlabel('Frequency (cph)', fontsize=12)
        ax2.xaxis.label.set_size(13)
        ax2.set_xlim(10 ** xmin, 10 ** xmax)

        #---- Second axis with spatial wave lengths 
        twiny = ax2.twiny()

        twiny.set_xscale('log', nonposx='clip')
        twiny.set_xlim(10 ** xmin, 10 ** xmax)

        # major ticks
        new_major_ticks = 10 ** np.arange(xmin+1 , xmax, 1.)
        new_major_ticklabels = 1. / new_major_ticks
        new_major_ticklabels = ["%.0f" % i for i in new_major_ticklabels]

        twiny.set_xticks(new_major_ticks)
        twiny.set_xticklabels(new_major_ticklabels, rotation=60, fontsize=12)

        # minor ticks
        A = np.arange(2, 10, 2)[np.newaxis]
        B = 10 ** (np.arange(-xmax, -xmin, 1)[np.newaxis])
        C = np.dot(B.transpose(), A)

        new_minor_ticklabels = C.flatten()
        new_minor_ticks = 1. / new_minor_ticklabels
        new_minor_ticklabels = ["%.0f" % i for i in new_minor_ticklabels]
        twiny.set_xticks(new_minor_ticks, minor=True)
        twiny.set_xticklabels(new_minor_ticklabels, minor=True, rotation=60,
                              fontsize=12)
        twiny.set_xlabel('Period (hour)', fontsize=12)

        # Y-Axis
        ax2.set_ylabel('PSD (m$^2$ cph$^{-1}$)', fontsize=12)
        
        # Title
        if ti1!='no':
            ax2.legend(loc=3)
        
        if title!='no':
            plt.title(title)
        
        # Grid
        ax2.grid(True, which='both')

        return ax2


# =====================================================================
# STATISTICS & REGION SELECTION
# =====================================================================

def Fstats(seldat,pval=95,pvalsym=False):
    """Mean, std, p{pval} percentile and skewness of the field (NaN-aware).

    pvalsym=True also returns the symmetric percentile p(100-pval) and the
    median. Prefer Fstats_optimized (same output, NaNs filtered once).
    Returns (mean, std, p{pval}, skew[, p{100-pval}, p50]).
    """
    # Step 1: Convert to a NumPy array
    data_np = seldat.values
    # Step 2: Flatten the NumPy array
    data_flat = data_np.flatten()
    # Step 3: Compute the stats
    # NOTE (known issue, left as-is): scipy.stats.skew returns a scalar;
    # '.data' on it is a memoryview and float() may fail (see Fstats_optimized).
    skewval = float(stats.skew(data_flat,nan_policy='omit').data)
    meanval = data_flat[~np.isnan(data_flat)].mean()
    p95val  = np.nanpercentile(data_flat,q=pval)
    if pvalsym:
        psym=100-pval
        print(psym)
        p5val = np.nanpercentile(data_flat, q=psym)
        p50val = np.nanpercentile(data_flat, q=50)
    stdval  = data_flat[~np.isnan(data_flat)].std()
    
    if pvalsym:
        return meanval, stdval, p95val, skewval, p5val, p50val
    else:
        return meanval, stdval, p95val, skewval


def Fstats_optimized(seldat, pval=95, pvalsym=False):
    """Same statistics as Fstats(), NaNs filtered once up front.

    Returns (mean, std, p{pval}, skew[, p{100-pval}, p50]);
    an all-NaN input returns NaNs.
    """
    # Compute basic stats with xarray
    meanval = seldat.mean(skipna=True).values.item()
    stdval = seldat.std(skipna=True).values.item()
    
    # Get flattened, NaN-filtered data once
    data_flat = seldat.values.ravel()  # slightly faster than flatten()
    data_flat = data_flat[~np.isnan(data_flat)]  # remove NaNs once

    if data_flat.size == 0:
        # Handle empty input case
        return (np.nan,) * (7 if pvalsym else 4)

    # Quantiles
    p95val = np.percentile(data_flat, q=pval)
    
    if pvalsym:
        p5val  = np.percentile(data_flat, q=100 - pval)
        p50val = np.percentile(data_flat, q=50)
    
    # Skewness
    skewval = stats.skew(data_flat)

    if pvalsym:
        return meanval, stdval, p95val, skewval, p5val, p50val
    else:
        return meanval, stdval, p95val, skewval


def Fmakestats2df(exps,var2sp,RHE,typ,varnam,varunits,diro,distmask,suffixnam=''):
    """Per-experiment statistics table of one variable over the dist2coast mask.

    For each experiment in `exps`, selects var2sp (Fselectdistmask),
    computes the stats (Fstats_optimized, pvalsym=True) and stores mean,
    std, p50, p05, p95, skewness plus the relative increases between
    consecutive experiments. Writes diro/stats{suffixnam}{RHE}hourly_
    {var2sp}.csv and returns the DataFrame.
    """
    
    # Container to store masked data
    masked_data = {}

    print("1- mask region")
    # 1. extract region to consider
    # Loop over experiments
    for expname, datarr in exps.items():
        try:
            # Apply selection for 'sivelo-t' from 'datice'
            seldat, sele1, sele2 = Fselectdistmask(datarr, typ=typ, var2sp=var2sp, distmask=distmask)
    
            # Store results
            masked_data[expname] = {
                'seldat': seldat,
                'e1t': sele1,
                'e2t': sele2
            }
        except Exception as e:
            print(f"Failed for {expname}: {e}")

    print("2- compute stats")
    # 2. compute stats and store in df
    # list of xarray variables:
    xarray_list = [v['seldat'] for v in masked_data.values()]
    
    
    # Create an empty DataFrame to store the results
    df = pd.DataFrame(columns=['Cd','mean', 'std', 'p50', 'p05','p95', 'skewness','meanincrease','stdincrease', 'p95increase', 'skewnessincrease'], index=[var.attrs['expe'] for var in xarray_list])
    
    # Apply Fstats function to each variable and store the results in the DataFrame
    for var in xarray_list:
        Cd = var.attrs['Cd']
        meanval, stdval, p95val, skewval, p5val, p50val = Fstats_optimized(var,pval=95,pvalsym=True)
        df.loc[var.attrs['expe']] = [Cd,meanval, stdval, p50val, p5val,p95val, skewval,'NaN','NaN','NaN','NaN']

    print("3- adjust the dataframe")
    df['meanincrease']=100*(df['mean']-df['mean'].shift(+1))/df['mean'].shift(+1)
    df['stdincrease']=100*(df['std']-df['std'].shift(+1))/df['std'].shift(+1)
    df['skewnessincrease']=100*(df['skewness']-df['skewness'].shift(+1))/df['skewness'].shift(+1)
    df['p95increase']=100*(df['p95']-df['p95'].shift(+1))/df['p95'].shift(+1)
    
    df['Cd'] = df['Cd'] * 1e-3

    if RHE=='EVP':
        # correct for Cd values
        df.loc["SABLEVP014", "Cd"] = 1.85e-3
        df.loc["SBLKBBM014", "Cd"] = 1.85e-3
        df.loc["SBLKEVP114", "Cd"] = 1.4e-3
        df.loc["SABLEVP114", "Cd"] = 1.4e-3
        df.loc["SBLKEVP030", "Cd"] = 3.0e-3
        df.loc["SABLEVP030", "Cd"] = 3.0e-3
        df.rename(index={"SBLKBBM014": "SBLKEVP014"}, inplace=True)
        df
        
        # Get current index as a list
        idx = df.index.tolist()
        
        # Remove 'SBLKEVP014' and reinsert it at position 1 (second)
        idx.remove('SBLKEVP014')
        idx.insert(2, 'SBLKEVP014')
        
        # Reindex the DataFrame
        df = df.loc[idx]


    df.to_csv(diro+'stats'+suffixnam+RHE+'hourly_'+var2sp+'.csv', index=True)
    print("saved to ... "+diro+'statsALL'+RHE+'hourly_'+var2sp+'.csv')

    return df


def Faddhistodat(dat,histo=True,nbins=[0,0.5,1],histtype='stepfilled',li=1,co="b",label="",al=1,pval=0.95,com='k',cop='k',lim='3',lip='2',alm=0.5,alp=0.7,listm='-',listp='-',lines=False):
    """Histogram of `dat` plus optional mean and p{pval} vertical lines.

    Returns (mean, p{pval}), computed with Fstats().
    """
    if histo:
        dat.plot.hist(bins=nbins,density=True,histtype=histtype,linewidth=li,alpha=al,color=co,label=label)
    meanval,stdval,p95val,skewval = Fstats(dat,pval=pval)
    if lines:
        plt.axvline(meanval, color=com, linestyle=listm, linewidth=lim,alpha=alm,zorder=10)
        plt.axvline(p95val, color=cop, linestyle=listp, linewidth=lip,alpha=alp,zorder=10)
    return meanval,p95val


def FcomputeGeoM(data,e1,e2):
        """ Compute the geographic mean of a field at each time step.
            
            Parameters:
            - data (float): xarray of dimension x,y,t 
            - e1 (float): xarray of dimension x,y that is the size of the data mesh in x direction
            - e2 (float): xarray of dimension x,y that is the size of the data mesh in y direction
    
            Return: gm (float) xarray of dimention t containing the global mean value
        """
        
        weighted_data =  data * e1.squeeze() 
        weighted_data =  weighted_data * e2.squeeze() 
        stacked_weighted_data = weighted_data.stack(z=("x", "y"))
        weights = e1 * e2
        weights = weights.squeeze()
        stacked_weights = weights.stack(z=("x", "y"))
        summed_weights = stacked_weights.sum(dim='z')
        gm = stacked_weighted_data.sum(dim="z") / summed_weights
        
        return gm


def Fselectreg(dat,meshmask,rect1,Lmask="false",varmask='tmaskutil'):
    """Select a rectangular subregion of `dat` plus its e1t/e2t metrics.

    rect1 = [x1, x2, y1, y2] in index space. If Lmask is true the region
    is masked with meshmask[varmask] > 0. Returns (dat, e1, e2).
    """
    # NOTE (known issue, left as-is): "false" is a truthy string, so the
    # unmasked branch never runs with the default argument.
    if (len(rect1)==4):
        rectdat = dat.isel(x=slice(rect1[0],rect1[1]),y=slice(rect1[2],rect1[3])).load()
        recte1 = meshmask.e1t.isel(x=slice(rect1[0],rect1[1]),y=slice(rect1[2],rect1[3])).load()
        recte2 = meshmask.e2t.isel(x=slice(rect1[0],rect1[1]),y=slice(rect1[2],rect1[3])).load()
        

    if Lmask:
        regmask = meshmask[varmask].isel(x=slice(rect1[0],rect1[1]),y=slice(rect1[2],rect1[3])).squeeze()
        rectdatmasked = rectdat.where(regmask>0)
        recte1masked = recte1.where(regmask>0)
        recte2masked = recte2.where(regmask>0)
        return rectdatmasked,recte1masked,recte2masked
    else:
        return rectdat,recte1,recte2


def Fselectdistmask(datarr,typ,var2sp,distmask):
    """`var2sp` from one expe dataset, masked by the dist2coast mask.

    typ selects the dataset ('datice'/'datoce'/'databl'); the field and
    the e1t/e2t metrics are kept where distmask.tmask >= 1. Sets the
    attrs expe, Cd, varnam, varunits. Returns (seldat, sele1, sele2).
    """
    if typ=='datoce':
        dat = datarr.datoce[var2sp]
        varnam=datarr.datoce[var2sp].long_name
        varunits=datarr.datoce[var2sp].units
    if typ=='datice':
        dat = datarr.datice[var2sp]
        varnam=datarr.datice[var2sp].long_name
        varunits=datarr.datice[var2sp].units
    if typ=='databl':
        dat = datarr.databl[var2sp]
        varnam=datarr.databl[var2sp].long_name
        varunits=datarr.databl[var2sp].units
    meshmask = datarr.meshmask
    
    seldat = dat.where(distmask.tmask>=1).load()
    sele1 = meshmask.e1t.where(distmask.tmask>=1).load()
    sele2 = meshmask.e2t.where(distmask.tmask>=1).load()
    # 
    seldat.attrs['expe'] = datarr.namexp
    seldat.attrs['Cd'] = datarr.Cd
    seldat.attrs['varnam'] = varnam
    seldat.attrs['varunits'] = varunits
    
    return seldat,sele1,sele2


def Fcomputetsm(dat,meshmask,rect1):
    """Time series of the geo mean over a box, or of a single point.

    rect1 = [x1, x2, y1, y2] -> area mean via FcomputeGeoM;
    rect1 = [x, y]           -> single point.
    """
    if (len(rect1)==4):
        rectdat = dat.isel(x=slice(rect1[0],rect1[1]+1),y=slice(rect1[2],rect1[3]+1)).load()
        recte1 = meshmask.e1t.isel(x=slice(rect1[0],rect1[1]+1),y=slice(rect1[2],rect1[3]+1)).load()
        recte2 = meshmask.e2t.isel(x=slice(rect1[0],rect1[1]+1),y=slice(rect1[2],rect1[3]+1)).load()
        tsm = FcomputeGeoM(rectdat,recte1,recte2)
    elif (len(rect1)==2):
        tsm = dat.isel(x=rect1[0],y=rect1[1]).load()
    else:
        print("ERROR, rect1 should provide 4 coordinates [x1,x2,y1,y2] or 2 coordinates [x,y]")
        

    return tsm


def compute_days_since_initialtime(d1, it):
    """
    Compute the number of days since the initial date.

    Parameters:
    d1: The object containing the time data, expected to have a method `datice.time_counter.to_index()`.
    it: The index to get the specific date from the time data.

    Returns:
    tuple: A tuple containing:
        - The number of days since the initial date with full precision.
        - The number of days since the initial date formatted to three decimal places.

    Usage:
        >>> days, days_str = li.compute_days_since_initialtime(allexps["ABLEVP903"], it)

    """
    
    # Extract the dates from the datice time_counter
    dates = d1.datice.time_counter.to_index()
    
    # Get the specific date and the initial date
    tdate = dates[it]
    initial_date = dates[0]

    # compute delta time
    delta = dates[1] - dates[0]
    
    # Calculate the time difference +initial delta
    time_difference = tdate - initial_date + delta
    
    # Calculate the number of days since the initial date with full precision
    days_since_initial_full = time_difference.total_seconds() / (24 * 3600)
    
    # Format the days since initial date to three decimal places
    days_since_initial_3f = f"{days_since_initial_full:.3f}"
    
    return days_since_initial_full, days_since_initial_3f


# =====================================================================
# FIGURE UTILITIES
# =====================================================================

def Fsaveplt(fig,diro,namo,dpifig=300):
    """Save plot to file.
    
    Parameters:
    - fig: Figure properties to save.
    - diro (str): Output directory.
    - namo (str): Name of the output plot.
    - dpifig (int): Resolution (dpi) of saved plot.
    
    Returns:
    None
   """
    
    fig.savefig(diro+namo+".png", facecolor=fig.get_facecolor(),
                edgecolor='none',dpi=dpifig,bbox_inches='tight', pad_inches=0.01)
    print(diro+namo+".png")
    plt.close(fig) 


def FaddDatlasLogo(fig1,alpha=0.6,path='/linkhome/rech/genige01/regi915/logo-datlas-RVB-noir.png',NbP=1,reg='old'):
    """Add Datlas logo to the figure.
    
    Parameters:
    - fig1: Figure properties.
    - alpha (float): Transparency of the logo.
    - path (str): Path to the Datlas logo image.
    
    Returns:
    None
    """
    # add Datlas logo
    im = plt.imread(path)
    if reg=="allarctic":
        newax = fig1.add_axes([0.15,0.12,0.05,0.05], anchor='SW',zorder=9000)
    elif reg=='beaufort':
        newax = fig1.add_axes([0.135,0.126,0.045,0.045], anchor='SW', zorder=9000)
    elif reg=='SValbard':
        newax = fig1.add_axes([0.85,0.26,0.045,0.045], anchor='SW', zorder=9000)
    elif reg=='allarcticressere':
        newax = fig1.add_axes([0.165,0.11,0.045,0.045], anchor='SW', zorder=9000)
    else:    
        if NbP==1:
            newax = fig1.add_axes([0.15,0.15,0.06,0.06], anchor='SW', zorder=9000)
        elif NbP==4:
            newax = fig1.add_axes([0.843,0.13,0.05,0.05], anchor='SW', zorder=9000)
        
    newax.imshow(im,alpha=alpha)
    newax.axis('off')
    return


def browse_maps(namo, *, diro, t0="2013-02-10", step="1D", stride=1, width="70%"):
    """In-notebook HTML slider to browse a saved PNG series.

    Frame dates are reconstructed as t0 + k * step from the file index
    encoded in the file names by run_map_series (the raw index in the
    simulation file): give t0 = the file start date and step = the file
    output frequency ('1h' for hourly icemod files, '1D' for daily ones),
    NOT the map spacing.

    namo  : base name of the PNG series (run_map_series' namo)
    diro  : directory holding the PNGs (the notebook config value)
    t0    : date of raw index 0
    step  : file output frequency, as a pandas Timedelta string
    stride: show every N-th frame
    width : CSS width of the slider block, e.g. '70%'

    Usage (from a notebook, `from libseaice import libseaice as li`):
        >>> li.browse_maps("map-siconc-wnd-TBLK06", diro=diro,
        ...                t0="2013-02-17", step="1h")
    """
    import base64, uuid
    from pathlib import Path
    from PIL import Image as PILImage
    from IPython.display import HTML, display

    files = sorted(Path(diro).glob(f"{namo}_*.png"))[::stride]
    if not files:
        print(f"no files matching {namo}_*.png in {diro}")
        return

    t0, step = pd.Timestamp(t0), pd.Timedelta(step)
    labels = [(t0 + k * step).strftime("%Y-%m-%d %H:%M")
              for k in (int(f.stem.split("_")[-1]) for f in files)]

    # small jpeg copies so the cell output stays light
    bdir = Path(diro) / "_browse"; bdir.mkdir(exist_ok=True)
    frames = []
    for f in files:
        j = bdir / (f.stem + ".jpg")
        if not j.exists():
            im = PILImage.open(f).convert("RGB")
            im.thumbnail((900, 900))
            im.save(j, quality=78)
        frames.append(base64.b64encode(j.read_bytes()).decode())

    uid = uuid.uuid4().hex[:8]        # unique per render: no ID collisions
    html = """
<div style="width:__WIDTH__; margin:0 auto">
  <img id="fr__UID__" style="width:100%; display:block">
  <input id="sl__UID__" type="range" min="0" max="__MAX__" value="0" style="width:100%; display:block">
  <div id="lb__UID__" style="font-family:monospace"></div>
</div>
<script>
(function(){
  var F = __FRAMES__, L = __LABELS__;
  var img = document.getElementById('fr__UID__'),
      sl  = document.getElementById('sl__UID__'),
      lb  = document.getElementById('lb__UID__');
  function go(i){ img.src = 'data:image/jpeg;base64,' + F[i]; lb.textContent = L[i]; }
  sl.oninput = function(){ go(this.value); };
  go(0);
})();
</script>
""".replace("__UID__", uid) \
   .replace("__WIDTH__", width) \
   .replace("__MAX__", str(len(frames) - 1)) \
   .replace("__FRAMES__", repr(frames)) \
   .replace("__LABELS__", repr(labels))
    display(HTML(html))
