/* The vectors and matrices that headers speak of */
#pragma once
typedef float simd_float2 __attribute__((ext_vector_type(2))), simd_float3 __attribute__((ext_vector_type(3))), simd_float4 __attribute__((ext_vector_type(4)));
typedef double simd_double2 __attribute__((ext_vector_type(2))), simd_double3 __attribute__((ext_vector_type(3))), simd_double4 __attribute__((ext_vector_type(4)));
typedef int simd_int2 __attribute__((ext_vector_type(2))), simd_int3 __attribute__((ext_vector_type(3))), simd_int4 __attribute__((ext_vector_type(4)));
typedef unsigned simd_uint2 __attribute__((ext_vector_type(2))), simd_uint3 __attribute__((ext_vector_type(3))), simd_uint4 __attribute__((ext_vector_type(4)));
typedef struct { simd_float2 columns[2]; } simd_float2x2;
typedef struct { simd_float3 columns[3]; } simd_float3x3;
typedef struct { simd_float4 columns[4]; } simd_float4x4;
typedef struct { simd_float3 columns[4]; } simd_float4x3;
typedef struct { simd_double4 columns[4]; } simd_double4x4;
typedef struct { simd_float4 vector; } simd_quatf;
typedef struct { simd_double4 vector; } simd_quatd;
typedef simd_float2 vector_float2; typedef simd_float3 vector_float3; typedef simd_float4 vector_float4; typedef simd_int2 vector_int2; typedef simd_int4 vector_int4; typedef simd_uint2 vector_uint2;
typedef simd_float4x4 matrix_float4x4; typedef simd_float3x3 matrix_float3x3; typedef simd_float2x2 matrix_float2x2; typedef simd_double4x4 matrix_double4x4;
typedef simd_double2 vector_double2; typedef simd_double3 vector_double3; typedef simd_double4 vector_double4; typedef simd_int3 vector_int3; typedef simd_uint3 vector_uint3; typedef simd_uint4 vector_uint4; typedef simd_float4x3 matrix_float4x3;
