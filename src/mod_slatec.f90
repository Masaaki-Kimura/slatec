!> mod_slatec.f90
!! Fortran module that provides a wrapper for selected SLATEC routines.
module mod_slatec
  use :: iso_fortran_env, only: real64, error_unit
  use :: ieee_arithmetic, only: ieee_quiet_nan, ieee_value
  implicit none
  private
  public :: slatec

  !> SLATEC module type.
  !! Encapsulates SLATEC routines as type-bound procedures.
  type :: slatec
  contains
    procedure, private :: dbesi_, zbesi_
    generic, public   :: besi => dbesi_, zbesi_
    procedure, public  :: dqag => dqag_
  end type slatec

  !------------------------------------------------------------
  ! Explicit interface to prefixed SLATEC routine DBESI
  !   SUBROUTINE DBESI (X, ALPHA, KODE, N, Y, NZ)
  !------------------------------------------------------------
  interface
    !> SLATEC DBESI subroutine interface
    subroutine slatec_dbesi(x, alpha, kode, n, y, nz)
      use, intrinsic :: iso_fortran_env, only: real64
      implicit none
      real(real64), intent(in)  :: x
      real(real64), intent(in)  :: alpha
      integer, intent(in):: kode
      integer, intent(in):: n
      real(real64), intent(out) :: y(n)
      integer, intent(out):: nz
    end subroutine slatec_dbesi
    
    !> SLATEC ZBESI subroutine interface
    subroutine slatec_zbesi(zr, zi, fnu, kode, n, cyr, cyi, nz, ierr)
      use, intrinsic :: iso_fortran_env, only: real64
      implicit none
      real(real64), intent(in)  :: zr, zi
      real(real64), intent(in)  :: fnu
      integer,      intent(in)  :: kode
      integer,      intent(in)  :: n
      real(real64), intent(out) :: cyr(n), cyi(n)
      integer,      intent(out) :: nz
      integer,      intent(out) :: ierr
    end subroutine slatec_zbesi
    
    !> SLATEC DQAG subroutine interface
    subroutine slatec_dqag(f, a, b, epsabs, epsrel, key, result, abserr, neval, ier, &
                            limit, lenw, last, iwork, work)
      use, intrinsic :: iso_fortran_env, only: real64
      implicit none
      interface
        function func_interface(x) result(res)
          use, intrinsic :: iso_fortran_env, only: real64
          real(real64), intent(in) :: x
          real(real64) :: res
        end function func_interface
      end interface
      procedure(func_interface) :: f
      real(real64), intent(in)  :: a, b
      real(real64), intent(in)  :: epsabs, epsrel
      integer,      intent(in)  :: key
      real(real64), intent(out) :: result
      real(real64), intent(out) :: abserr
      integer,      intent(out) :: neval
      integer,      intent(out) :: ier
      integer,      intent(in)  :: limit, lenw
      integer,      intent(out) :: last
      integer,      intent(out) :: iwork(limit)
      real(real64), intent(out) :: work(lenw)
    end subroutine slatec_dqag

  end interface
 
contains

  !> @brief Wrapper for the SLATEC DBESI subroutine
  !! Computes the modified Bessel function of the first kind I_alpha(x).
  !! @return An array of computed Bessel function values
  !! @param this  The SLATEC module instance
  !! @param x     Real argument (x >= 0)
  !! @param alpha Order (alpha >= 0, non-integer allowed)
  !! @param n     Number of orders (alpha ... alpha+n-1)
  !! @param kode (optional)  1: I_alpha(x), 2: exp(-x)*I_alpha(x) (optional, default=1)
  !! @param ierr (optional) Error flag (0: success, non-zero: error)
  function dbesi_(this, x, alpha, n, kode, ierr) result(val)
    ! arguments
    class(slatec), intent(in) :: this
    real(real64), intent(in)  :: x
    real(real64), intent(in)  :: alpha
    integer, intent(in):: n
    integer, intent(in), optional :: kode
    integer, intent(out), optional :: ierr
    ! local variables
    real(real64), allocatable :: val(:)
    integer :: nz, kd, ie
    
    ! body
    associate(unused => this); end associate ! to avoid unused argument warning
    kd = 1    ! default kode
    if (present(kode)) kd = kode
    ! input validation
    ie = 0
    if(x < 0.0_real64) ie = 1
    if(alpha < 0.0_real64) ie = 1
    if(kd /= 1 .and. kd /= 2) ie = 1
    if(n < 1) ie = 1
    if(present(ierr)) ierr = ie
    ! handle error case
    if(ie /= 0) then
      allocate(val(0))
      return
    end if
    ! call SLATEC_DBESI to compute values
    allocate(val(n))
    call slatec_dbesi(x, alpha, kd, n, val, nz)
  end function dbesi_


  !> @brief Wrapper for the SLATEC ZBESI subroutine
  !! Computes the modified Bessel function of the first kind I_fnu(z) for complex z.
  !! @return An array of computed Bessel function values
  !! @param z     Complex argument
  !! @param alpha Order (fnu >= 0, non-integer allowed)
  !! @param n     Number of orders (fnu ... fnu+n-1)
  !! @param kode (optional)  1: I_fnu(z), 2: exp(-|z|)*I_fnu(z) (optional, default=1)
  !! @param ierr (optional) Error flag (0: success, non-zero: error)
  function zbesi_(this, z, alpha, n, kode, ierr) result(val)
    use, intrinsic :: iso_fortran_env, only: real64
    ! return value
    complex(real64), allocatable :: val(:)
    ! arguments
    class(slatec),  intent(in) :: this
    complex(real64),intent(in) :: z
    real(real64),   intent(in) :: alpha
    integer,        intent(in) :: n
    integer,        intent(in),  optional :: kode
    integer,        intent(out), optional :: ierr
    ! local variables
    real(real64),    allocatable :: cyr(:), cyi(:)
    integer :: nz, kd, ie, ierr_amos

    ! body
    associate(unused => this); end associate  ! to avoid unused argument warning
    kd = 1 ! default kode
    if (present(kode)) kd = kode ! set kode if provided
    ! input validation
    ie = 0
    if (alpha < 0.0_real64) ie = 1
    if (kd /= 1 .and. kd /= 2) ie = 1
    if (n < 1) ie = 1
      ! set ierr if provided
    if (ie /= 0) then
      if (present(ierr)) ierr = ie
      allocate(val(0))
      return
    end if
    ! call SLATEC_ZBESI to compute values
    allocate(val(n), cyr(n), cyi(n))
    call slatec_zbesi(real(z,real64), aimag(z), alpha, kd, n, cyr, cyi, nz, ierr_amos)
    ! combine real and imaginary parts into complex array
    val = cmplx(cyr, cyi, kind=real64)
    if (present(ierr)) ierr = ierr_amos
  end function zbesi_

  !> @brief Wrapper for the SLATEC DQAG subroutine
  !! Performs adaptive numerical integration over a finite interval.
  !! @return The computed integral value
  !! @param this    The SLATEC module instance
  !! @param f       The integrand function defined as a function f(x)
  !! @param a       Lower limit of integration
  !! @param b       Upper limit of integration
  !! @param epsabs  (optional) Absolute error tolerance (default=1.49e-8)
  !! @param epsrel  (optional) Relative error tolerance (default=1.49e-8)
  !! @param key     (optional) Integration rule key (1 to 6, default=6)
  !! @param limit   (optional) Maximum number of subintervals (default=50)
  !! @param abserr  (optional) Estimated absolute error
  !! @param neval   (optional) Number of function evaluations
  !! @param ier     (optional) Error flag (0: success, non-zero: error)
  !! @param last    (optional) Number of subintervals used (should be <= limit)
  function dqag_(this, f, a, b, &
                 epsabs, epsrel, key, limit, abserr, neval, ier, last) result(res)
    use, intrinsic :: iso_fortran_env, only: real64
    implicit none
    ! return value
    real(real64) :: res
    ! return values (optional)
    real(real64), optional :: abserr
    integer,      optional :: neval, ier, last
    ! arguments
    class(slatec), intent(in) :: this
    interface
      function func_interface(x) result(r)
        use, intrinsic :: iso_fortran_env, only: real64
        real(real64), intent(in) :: x
        real(real64) :: r
      end function func_interface
    end interface
    procedure(func_interface) :: f
    real(real64), intent(in) :: a, b
    real(real64), intent(in), optional :: epsabs, epsrel
    integer,      intent(in), optional :: key, limit
    ! local variables
    integer :: lenw_, key_, limit_, neval_, ier_, last_
    real(real64) :: epsabs_, epsrel_, abserr_
    integer, allocatable :: iwork(:)
    real(real64), allocatable :: work(:)

    associate(unused => this); end associate ! to avoid unused argument warning
    ! defaults
    epsabs_ = 1.49e-8_real64; if (present(epsabs)) epsabs_ = epsabs
    epsrel_ = 1.49e-8_real64; if (present(epsrel)) epsrel_ = epsrel
    key_    = 6;              if (present(key))    key_    = key
    limit_  = 50;             if (present(limit))  limit_  = limit
    ! check options
    if (limit_ < 1 .or. key_ < 1 .or. key_ > 6 .or. epsabs_ < 0 .or. epsrel_ < 0) then
      write(error_unit,*) 'dqag_: invalid limit or key value'
      if (present(ier)) ier = 6
      res = ieee_value(res, ieee_quiet_nan)
      return
    end if

    lenw_ = 4 * limit_
    allocate(iwork(limit_))
    allocate(work(lenw_))

    ! init outputs (defensive)
    abserr_ = 0.0_real64
    neval_  = 0;   ier_    = 0;   last_   = 0
    ! call SLATEC_DQAG
    call slatec_dqag(f, a, b, epsabs_, epsrel_, key_, res, &
                    abserr_, neval_, ier_, limit_, lenw_, last_, iwork, work)
    ! pass back optional outputs
    if (present(abserr)) abserr = abserr_
    if (present(neval))  neval  = neval_
    if (present(ier))    ier    = ier_
    if (present(last))   last   = last_
  end function dqag_

end module mod_slatec
