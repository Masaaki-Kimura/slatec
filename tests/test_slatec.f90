program test_slatec
  use, intrinsic :: iso_fortran_env, only: real64, output_unit, error_unit
  use, intrinsic :: ieee_arithmetic, only: ieee_is_nan
  use mod_slatec, only: slatec  
  implicit none

  !%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
  !> block to test dqag_ routine
  test_dqag: block
    type(slatec) :: sl
    real(real64) :: res, exact, relerr
    real(real64) :: abserr
    integer :: neval, ier, last

    ! -----------------------------
    ! Test 1: integral of exp(-x^2) from 0 to 1
    ! exact = 0.5*sqrt(pi)*erf(1)
    ! -----------------------------
    exact = 0.5_real64 * sqrt(acos(-1.0_real64)) * erf(1.0_real64)

    res = sl%dqag(f_gauss, 0.0_real64, 1.0_real64, &
                  epsabs=1.0e-12_real64, epsrel=1.0e-12_real64, &
                  key=6, limit=100, &
                  abserr=abserr, neval=neval, ier=ier, last=last)

    if (ier /= 0) then
      write(error_unit,'(a,i0)') 'Test 1 FAILED: ier = ', ier
      write(error_unit,'(a,es24.16)') 'res    = ', res
      write(error_unit,'(a,es24.16)') 'abserr  = ', abserr
      write(error_unit,'(a,i0)') 'neval  = ', neval
      write(error_unit,'(a,i0)') 'last   = ', last
      stop 1
    end if

    relerr = abs(res - exact) / max(1.0_real64, abs(exact))

    write(output_unit,'(a)') '--- Test 1: integral exp(-x^2) on [0,1] ---'
    write(output_unit,'(a,es24.16)') 'res    = ', res
    write(output_unit,'(a,es24.16)') 'exact  = ', exact
    write(output_unit,'(a,es24.16)') 'abs err= ', abs(res-exact)
    write(output_unit,'(a,es24.16)') 'abserr (DQAG estimate)= ', abserr
    write(output_unit,'(a,i0)') 'neval  = ', neval
    write(output_unit,'(a,i0)') 'last   = ', last
    write(output_unit,'(a,es24.16)') 'relerr = ', relerr

    if (relerr > 1.0e-10_real64) then
      write(error_unit,'(a)') 'Test 1 FAILED: relerr too large'
      stop 2
    end if

    ! -----------------------------
    ! Test 2: invalid key should return ier=6 and NaN res (per your wrapper policy)
    ! -----------------------------
    res = sl%dqag(f_gauss, 0.0_real64, 1.0_real64, &
                  key=999, limit=50, &
                  abserr=abserr, neval=neval, ier=ier, last=last)

    write(output_unit,'(a)') '--- Test 2: invalid key ---'
    write(output_unit,'(a,i0)') 'ier   = ', ier
    write(output_unit,'(a,l1)') 'res is NaN? ', ieee_is_nan(res)

    if (ier /= 6) then
      write(error_unit,'(a,i0)') 'Test 2 FAILED: expected ier=6, got ', ier
      stop 3
    end if
    if (.not. ieee_is_nan(res)) then
      write(error_unit,'(a)') 'Test 2 FAILED: expected res=NaN'
      stop 4
    end if

    write(output_unit,'(a)') 'All dqag_ tests PASSED.'
    write(output_unit,'(A)') '################################################################'
    write(output_unit,*) 
    
  end block test_dqag
  !%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%



  !%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
  !> block to test besi routine
  test_besi: block
    type(slatec) :: sl
    real(real64), allocatable :: y(:)
    real(real64) :: x, alpha
    complex(real64) :: z
    complex(real64), allocatable :: zy(:)
    integer :: n, ierr, k

    ! Example: compute I_{alpha}(x), I_{alpha+1}(x), ... I_{alpha+n-1}(x)
    x     = 3.0_real64
    z     = cmplx(x, 0.0_real64,kind=real64)
    alpha = 0.5_real64
    n     = 5

    y = sl%besi(x, alpha, n, kode=1, ierr=ierr)
    if (ierr /= 0) then
      write(*,*) "Input error in s%besi. ierr=", ierr
      stop 1
    end if

    write(*,'(a,f10.4)') "x     = ", x
    write(*,'(a,f10.4)') "alpha = ", alpha
    write(*,'(a,i0)')    "n     = ", n
    write(*,*) "Unscaled: Y(k) = I_{alpha+k-1}(x)"
    do k = 1, n
      write(*,'(i3,2x,f24.16)') k, y(k)
    end do

    y = sl%besi(x, alpha, n, kode=2, ierr=ierr)
    if (ierr /= 0) then
      write(*,*) "Input error in s%besi (scaled). ierr=", ierr
      stop 1
    end if

    write(*,*) "Scaled:   Y(k) = exp(-x)*I_{alpha+k-1}(x)"
    do k = 1, n
      write(*,'(i3,2x,2f24.16)') k, y(k), y(k)*exp(x)
    end do


    zy = sl%besi(z, alpha, n, kode=1, ierr=ierr)
    if (ierr /= 0) then
      write(*,*) "Input error in s%besi. ierr=", ierr
      stop 1
    end if

    write(*,'(a,2f10.4)') "z     = ", z
    write(*,'(a,f10.4)') "alpha = ", alpha
    write(*,'(a,i0)')    "n     = ", n
    write(*,*) "Unscaled: Y(k) = I_{alpha+k-1}(x)"
    do k = 1, n
      write(*,'(i3,2x,2f24.16)') k, zy(k)
    end do
  end block test_besi
  
  
  
  
  
  !%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

  contains

  ! integrand for test_dqag
  function f_gauss(x) result(r)
    use, intrinsic :: iso_fortran_env, only: real64
    implicit none
    real(real64), intent(in) :: x
    real(real64) :: r
    r = exp(-x*x)
  end function f_gauss


end program test_slatec
