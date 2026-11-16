"""
***************************************************************************************************
							Written by Jim Rowe
								2026-11-15
						 University of Sheffield
***************************************************************************************************


"""

from ij 							import IJ, ImageStack, ImagePlus,CompositeImage
from fiji.util.gui 					import GenericDialogPlus
from ij.process 					import ImageProcessor, StackStatistics, ImageConverter, FloatProcessor, ImageConverter
from mpicbg.imglib.algorithm.fft 	import PhaseCorrelation
from mpicbg.imglib.image 			import ImagePlusAdapter
from ij.gui 						import Roi



def extractChannel(imp, nChannel, nFrame):
	"""extract a channel from the image, at a given frame returning a new imagePlus labelled with the channel name"""
	stack = imp.getImageStack()
	ch=ImageStack(imp.width, imp.height)
	for i in range(imp.getNSlices()):
		index = imp.getStackIndex(nChannel, i, nFrame)
		ch.addSlice(str(i), stack.getProcessor(index))
	imp3 = ImagePlus("Channel " + str(nChannel), ch).duplicate()
	stats =StackStatistics(imp3) 
	IJ.setMinAndMax(imp3, stats.min, stats.max)
	return imp3
	
def concatChannelImpToStacks(masterStack, impToAdd):
	"""takes an IMP and adds it to a stack, returning the concatenated stack"""
	impToAddStack=impToAdd.getImageStack()
	deststack = ImageStack(impToAdd.width, impToAdd.height)  
	for i in xrange(1, impToAdd.getNSlices()+1):
		try:	
			deststack.addSlice(impToAddStack.getProcessor(i))	
			deststack.addSlice(masterStack.getProcessor(i))	
		except: print "FAILED To addto stack for: "+ impToAdd.getTitle() +" " + str(i)	
	return deststack
	
def extractFrame(imp, nFrame):
	"""extract a frame from the image, returning a new 16 bit imagePlus labelled with the channel name"""
	stack = imp.getImageStack()
	fr=ImageStack(imp.width, imp.height)
	for i in range(1, imp.getNSlices() + 1):
		for nChannel in range(1, imp.getNChannels()+1):
			index = imp.getStackIndex(nChannel, i, nFrame)
			fr.addSlice(str(i), stack.getProcessor(index))
	imp3 = ImagePlus("Frame " + str(nFrame), fr).duplicate()
	imp3.setDimensions(imp.getNChannels(), imp.getNSlices(), 1)
	comp = CompositeImage(imp3, CompositeImage.COMPOSITE)  
	comp.show()
	return comp

def errorDialog(message):
	"""Outputs a given error for end users"""
	gd = GenericDialogPlus("Error")
	gd.addMessage(message)
	gd.showDialog()
	return

def optionsDialog(imp):
	"""Choose channels dialog"""
	gd = GenericDialogPlus("Channel Aligner")
	types = []
	for i in xrange(1, imp.getNChannels()+1):
		types.append(str(i))
	gd.addMessage("Translation-only 3D channel alignment.")
	gd.addChoice("Channel to align to (fixed)", types, types[0])
	gd.addChoice("Channel to align (to move)", types, types[0])
	
	choices=gd.getChoices()
	
	fixed=int(choices.get(0).getSelectedItem())
	moves=int(choices.get(1).getSelectedItem())
	
	gd.showDialog()
	
	fixed=int(choices.get(0).getSelectedItem())
	moves=int(choices.get(1).getSelectedItem())	
	if gd.wasCanceled():

		IJ.exit()
		
	return fixed, moves

def zprocess(imp1, multiplier):

	"""Z project channel, scale the image, then DoG to remove noise/background before Sobel to find edges"""
	gfx1=clij2.push(imp1)


	gfx2=clij2.create([imp1.getWidth(),imp1.getHeight()], clij2.UnsignedShort)
	gfx3=clij2.create([imp1.getWidth()*multiplier,imp1.getHeight()*multiplier], clij2.UnsignedShort)
	gfx4=clij2.create(gfx3)
	
	clij2.maximumZProjection(gfx1, gfx2)
	clij2.scale2D(gfx2,gfx3,multiplier, multiplier)
	clij2.differenceOfGaussian2D(gfx3,gfx4,multiplier*2, multiplier*2,multiplier, multiplier)
	clij2.sobel(gfx4,gfx3)
	
	Zproj=clij2.pull(gfx4)
	clij2.clear()
	return Zproj

def Xprocess(imp1, multiplier):
	"""X project channel, scale the image, then DoG to remove noise/background before Sobel to find edges,
	will probably combine with the above later"""
	gfx1=clij2.push(imp1)
	gfx2=clij2.create([imp1.getNSlices(),imp1.getHeight()], clij2.UnsignedShort)
	gfx3=clij2.create([imp1.getNSlices()*multiplier,imp1.getHeight()*multiplier], clij2.UnsignedShort)
	gfx4=clij2.create(gfx3)
	
	clij2.maximumXProjection(gfx1, gfx2)
	pxMin = clij2.getMinimumOfAllPixels(gfx2)
	gfx5=clij2.create(gfx2)
	gfx6=clij2.create(gfx2)
	clij2.set(gfx5,pxMin)
	clij2.subtractImages(gfx2,gfx5,gfx6)

	clij2.scale2D(gfx6,gfx3,multiplier, multiplier)
	clij2.differenceOfGaussian2D(gfx3,gfx4,multiplier*2, multiplier*2,multiplier, multiplier)
	clij2.sobel(gfx4,gfx3)
	
	Xproj=clij2.pull(gfx3)
	#Xproj.show()
	clij2.clear()
	return Xproj
def normalizeBrightness(imp1, imp2):
	"""reduces brightness of imp1 to match that of imp2"""	
	clij2.clear()
	gfx1=clij2.push(imp1)
	gfx2=clij2.push(imp2)
	mean1=clij2.getMeanOfAllPixels(gfx1)
	mean2=clij2.getMeanOfAllPixels(gfx2)
	clij2.multiplyImageAndScalar(gfx1,gfx2,mean2/mean1)
	imp1 = clij2.pull(gfx2)
	clij2.clear()
	return imp1

def Crop3d(x,y,z,imp):
	"""Performs a 3D crop, of the aligned images based on the x, y, z translation matrix"""
	xw=imp.getWidth()-abs(int(x))
	yw=imp.getHeight()-abs(int(y))
	zw=imp.getNSlices()-abs(int(z))
	imp = ImagePlus("cropped", imp.getStack().crop(max(0,0+int(x)), max(0,0+int(y)),max(0,0+int(z)), xw,yw,zw) ) 
	return imp

if __name__ == "__main__":
	
	
	#give install instructions for CLIJ if not installed
	
	try: 
		from net.haesleinhuepf.clij2 import CLIJ2
	
	except:
		errorDialog("""This plugin requires clij2 to function. 
		
		To install please follow these instructions: 
		
		1. Click Help>Update> Manage update sites
		2. Make sure the "clij2" update site is selected.
		3. Click Close> Apply changes.
		4. Close and reopen ImageJ""")
	
	
	clij2 = CLIJ2.getInstance()
	clij2.clear()
	
	#get the current image
	imp1= IJ.getImage()
	totalFrames=imp1.getNFrames() +1
	fixed, moves = optionsDialog(imp1)
	
	#Option to crop the aligned image to just where both stacks are in frame
	crop=1
	
	#multiplier determines sub-pixel accuracy. 1/multiplier gives the minimum movement. Not much point going beyond 5 (0.2 acc) I feel
	multiplier=5

	for nFrame in xrange(1, totalFrames):
		clij2.clear()
		#Extract fixed and moving channels
		fixedImp=extractChannel(imp1, fixed, nFrame)
		fixedImp.setTitle('fixed')
		movesImp= extractChannel(imp1, moves, nFrame)
		movesImp.setTitle('moves')
		
		#preprocess channels so for x,y registration
		
		fixedZproj = zprocess(fixedImp, multiplier)
		movesZproj = zprocess(movesImp, multiplier)
		movesZproj = normalizeBrightness(movesZproj, fixedZproj)
		
		#preprocess channels so for y,z registration
		movesXproj = Xprocess(movesImp, multiplier)
		fixedXproj = Xprocess(fixedImp, multiplier)
		movesXproj=normalizeBrightness(movesXproj, fixedXproj)
		
		#register the images and get the x y z shifts

		phc = PhaseCorrelation(ImagePlusAdapter.wrap(fixedZproj), ImagePlusAdapter.wrap(movesZproj))
	 	phc.process()
		pxy = phc.getShift().getPosition() 
		
		phc = PhaseCorrelation(ImagePlusAdapter.wrap(fixedXproj), ImagePlusAdapter.wrap(movesXproj))
	 	phc.process()
		pzy = phc.getShift().getPosition() 

		x=(pxy[0]/float(multiplier))
		y=(pxy[1]/float(multiplier))
		z=(pzy[0]/float(multiplier))

		#tranlate the image to be moved
		print('Translation matrix x:'+ str(x)+ ', y: '+ str(y) + ' z: ' +str(z))
		clij2.clear()
		gtx1= clij2.push(movesImp)
		gtx2= clij2.create(gtx1)
		clij2.translate3D(gtx1, gtx2, x,y,z)
		movedImp=clij2.pull(gtx2)
		clij2.clear()
		
		#crop the images 
		if crop==1:
			movedImp= Crop3d(x,y,z,movedImp)
			fixedImp= Crop3d(x,y,z,fixedImp)
		stack = fixedImp.getImageStack()
		stack=concatChannelImpToStacks(stack, movedImp)
		cal=imp1.getCalibration()
		alignedImp=ImagePlus("aligned image", stack)
		alignedImp.setDimensions(2, imp1.getNSlices(), 1)
		alignedImp.setCalibration(cal)
		alignedImp = CompositeImage(alignedImp, CompositeImage.COMPOSITE)  
		alignedImp.show()
		print "done"
