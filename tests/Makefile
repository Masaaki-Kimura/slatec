# Compiler (override at command line: make FC=ifx)
FC = gfortran

INCLUDES := -I../build/include
LIBPATH  := ../build/lib
LDFLAGS  := -L$(LIBPATH) -Wl,-rpath,'$$ORIGIN/$(LIBPATH)'
FLIBS    := -lslatec

# Compiler options
FOPT_COMMON := -cpp -O2

ifeq ($(FC),gfortran)
  FOPT := $(FOPT_COMMON) -Wall -Wextra
else ifeq ($(FC),ifx)
  FOPT := $(FOPT_COMMON) -warn all
else
  $(error Unknown FC=$(FC). Use FC=gfortran or FC=ifx)
endif


TARGET= test_slatec.exe
all: ${TARGET}

SLATEC = libslatec.a


#########################################################################################
# Build rules
# General rule to build TARGET
# This compiles OBJS and TARGET.o
%.exe: %.o
	${FC} ${FOPT} ${INCLUDES} ${LDFLAGS} -o $@ $^ ${FLIBS}


#########################################################################################
.PRECIOUS : %.o # Do not remove .o files
.PHONY: all clean

#########################################################################################
# putterm rule
%.o: %.f90
		${FC} ${FOPT} ${INCLUDES} -c $<
%.mod: %.f90
		${FC} ${FOPT} ${INCLUDES} -c $<
%.o: %.f
		${FC} ${FOPT} ${INCLUDES} -c $<

# clean
clean:
	@rm -f ${TARGET} *.exe *.o *.mod *.i90 *~


