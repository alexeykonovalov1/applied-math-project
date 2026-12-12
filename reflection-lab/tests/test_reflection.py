"""Numerical acceptance checks for Reflection Lab. Run from the project root."""
import unittest
import math
import numpy as np
from expressions import parse, InputError
from reflection import compute
from presets import PRESETS


def example(name, mutual=False):
    p=next(p for p in PRESETS if p['id']==name)
    return compute(p['f'],p['g'],p['source'],p['mirror'],p['count'],mutual)


class ProjectTests(unittest.TestCase):
    def test_every_preset_both_directions_and_midpoint(self):
        for p in PRESETS:
            with self.subTest(preset=p['id']):
                data=example(p['id'],True)
                self.assertFalse(data['gaps'])
                for direction in ('forward','reverse'):
                    samples=np.array(data[direction]['points'])
                    self.assertGreaterEqual(len(samples),p['count'])
                    start, foot, final=np.split(samples,3,axis=1)
                    np.testing.assert_allclose((start+final)/2,foot,atol=1e-12)
                    np.testing.assert_allclose(start+60*(foot-start)/30,final,atol=1e-12)

    def test_parabola_stationary_equation_and_fixed_points(self):
        x,y,u,v,r,s=np.array(example('line_across_parabola')['forward']['points']).T
        np.testing.assert_allclose(2*u**3+(1-2*x)*u-x,0,atol=1e-12)
        np.testing.assert_allclose(v,u*u)
        for a in (0,1):
            idx=np.argmin(abs(x-a))
            np.testing.assert_allclose([r[idx],s[idx]],[a,a],atol=1e-12)

    def test_direct_projections(self):
        for name in ['sine_horizontal','cubic_diagonal','exponential']:
            x,y,u,v,r,s=np.array(example(name)['forward']['points']).T
            expected={'sine_horizontal':[x,0.5-y], 'cubic_diagonal':[y,x],
                      'exponential':[-x,np.exp(x)]}[name]
            np.testing.assert_allclose([r,s],expected,atol=1e-12)

    def test_quartic_keeps_both_closest_points(self):
        data=example('line_quartic')['forward']
        self.assertEqual(data['ties'],1)
        self.assertEqual(len(data['points']),122)
        a,b=[p for p in data['points'] if abs(p[0])<1e-12]
        self.assertLess(a[2],0)
        self.assertAlmostEqual(a[2],-b[2],places=7)
        self.assertAlmostEqual(a[3],b[3],places=7)

    def test_numerical_competing_minima(self):
        img=compute('1+0.15sin(2x)','x^2',[-2,2],[-2,2],401)
        feet=[u for x,y,u,v,r,s in img['forward']['points'] if x==0]
        np.testing.assert_allclose(feet,[-math.sqrt(.5),math.sqrt(.5)],atol=1e-7)
        data=example('quadratic_cosine')
        for x,y,u,v,r,s in data['forward']['points']:
            self.assertAlmostEqual(v,.55*math.cos(3*u),places=12)
            self.assertAlmostEqual((u-x)+(v-y)*(-1.65*math.sin(3*u)),0,places=5)

    def test_endpoint_and_corner(self):
        data=compute('0','abs(x)',[-4,4],[-1,1],21)
        self.assertEqual(data['forward']['points'][0][2],-1)
        self.assertEqual(data['forward']['points'][-1][2],1)
        data=compute('-1','abs(x)',[-1,1],[-2,2],21)
        self.assertEqual(data['forward']['points'][10][2:4],(0.,0.))

    def test_undefined_samples_and_poles(self):
        data=compute('sqrt(x)','x',[-1,1],[-2,2],21)
        self.assertEqual(data['forward']['skipped'],10)
        self.assertTrue(data['gaps'])
        data=compute('1/(x-.3333)','0',[-1,1],[-1,1],21)
        self.assertIn(None,data['original'])
        with self.assertRaises(InputError):
            compute('x','sqrt(-1)',[-1,1],[-1,1],21)

    def test_vertical_reverse(self):
        data=compute('x','x = 2',[-1,1],[-1,1],21,True)
        self.assertEqual(data['vertical'],2.)
        for x,y,u,v,r,s in data['reverse']['points']:
            np.testing.assert_allclose([r,s],[y,2],atol=1e-12)

    def test_math_syntax(self):
        for text, x, expected in [('2(x+1)(x-1)',3,16), ('sin(pi/2)',0,1), ('-x^2',2,-4),
                                  ('x³+x⁴',-2,8), ('2e-1x',5,1),('cos(2x)',0,1),
                                  ('x**2',2,4),('ln(exp(x))',1,1)]:
            self.assertAlmostEqual(parse(text,'f')(x),expected)

    def test_rejects_invalid_inputs(self):
        for text in ('', 'sin(', '2//3','x[0]', '1/','y','x.foo','print(1)','x,2','2**','x=4','lambda x:x'):
            with self.subTest(expr=text),self.assertRaises(InputError):
                parse(text,'f')
        for limits in ([1,1],[5,-3],[-math.inf,1]):
            with self.assertRaises(InputError):
                compute('x','x^2',limits,[-2,2],121)


if __name__=='__main__':
    unittest.main()
